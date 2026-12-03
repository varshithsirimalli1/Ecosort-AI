"""Google Gemini AI image analysis service using the official google-genai SDK."""

import json
import logging
import re
from typing import Any

from google import genai
from google.genai import types
from pydantic import ValidationError

from app.config import get_settings
from app.schemas.analysis import ALLOWED_WASTE_CATEGORIES, GeminiWasteAnalysisSchema

logger = logging.getLogger(__name__)

ECOSORT_SYSTEM_INSTRUCTION = f"""You are EcoSort AI, an environmental food-waste identification and management assistant.

Analyze the uploaded image carefully.

Identify visible food items, food scraps, packaging, or waste materials.

Classify the visible waste into exactly one of these categories:
{", ".join(ALLOWED_WASTE_CATEGORIES)}

Provide practical recommendations for preventing waste, possible reuse, composting, recycling, and responsible disposal.

CRITICAL SAFETY AND ACCURACY RULES:
1. Do not assume that visually questionable food is safe to consume.
2. Never claim that food is safe to eat based solely on a photograph. Set food_safety.status to "uncertain", "caution_advised", or "not_for_consumption".
3. If food appears spoiled, moldy, discolored, or its storage history is unknown, advise caution and recommend following reliable food-safety guidance. Do not encourage consuming questionable food.
4. Composting recommendations must account for the fact that meat, dairy, fats/oils, and cooked foods may not be suitable for ordinary home composting.
5. Recycling instructions must not invent local municipal recycling rules, bin colors, or collection services; advise checking local guidelines and rinsing/separating materials where appropriate.
6. If the image is blurry, dark, ambiguous, or does not clearly show food or waste, explain uncertainty clearly in uncertainty_notes instead of inventing an identification.
7. Do not invent environmental statistics or unverified numerical claims.

Return valid structured JSON matching the requested schema."""


class GeminiConfigurationError(RuntimeError):
    """Raised when Gemini API credentials are missing."""


class GeminiServiceError(RuntimeError):
    """Raised when Gemini fails, times out, or returns invalid structured output."""


def _strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    return text


def _parse_gemini_payload(raw_text: str) -> GeminiWasteAnalysisSchema:
    if not raw_text or not raw_text.strip():
        raise GeminiServiceError("AI returned an empty response.")

    cleaned = _strip_json_fences(raw_text)
    try:
        parsed_json: Any = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        logger.warning("Gemini returned invalid JSON: %s", exc)
        raise GeminiServiceError("AI response was not valid JSON.") from exc

    try:
        validated = GeminiWasteAnalysisSchema.model_validate(parsed_json)
    except ValidationError as exc:
        logger.warning("Gemini JSON failed schema validation: %s", exc)
        raise GeminiServiceError("AI response did not match the expected EcoSort schema.") from exc

    # Enforce safety rule: ensure food safety advice never promises visual safety.
    lower_advice = validated.food_safety.advice.lower()
    if "guaranteed safe" in lower_advice or "definitely safe to eat" in lower_advice:
        validated.food_safety.status = "caution_advised"
        validated.food_safety.advice = (
            "Visual appearance alone cannot confirm food safety. "
            "Verify storage temperature, time, odor, and reliable food-safety guidelines before consuming."
        )

    return validated


FALLBACK_GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
)


def _sanitize_model_name(name: str | None) -> str:
    cleaned = (name or "").strip()
    if not cleaned or "=" in cleaned or any(ch.isspace() for ch in cleaned):
        return FALLBACK_GEMINI_MODELS[0]
    return cleaned


class GeminiWasteAnalyzer:
    """Reusable Google Gemini image analysis service."""

    def __init__(self, api_key: str | None = None, model_name: str | None = None) -> None:
        settings = get_settings()
        self.api_key = (api_key if api_key is not None else settings.gemini_api_key).strip()
        raw_model = model_name if model_name is not None else settings.gemini_model
        self.model_name = _sanitize_model_name(raw_model)

    def _candidate_models(self) -> list[str]:
        models: list[str] = []
        for m in [self.model_name, *FALLBACK_GEMINI_MODELS]:
            if m and m not in models:
                models.append(m)
        return models

    def analyze_image(self, image_bytes: bytes, mime_type: str) -> GeminiWasteAnalysisSchema:
        """Send validated image bytes to Google Gemini and return validated structured output."""
        if not self.api_key:
            raise GeminiConfigurationError(
                "GEMINI_API_KEY is not configured on the backend."
            )

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(
                timeout=35_000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        prompt = (
            "Analyze this image for food waste identification, classification, food safety caution, "
            "waste prevention, reuse options, composting suitability, packaging recycling guidance, "
            "responsible disposal, environmental impact awareness, additional practical tips, and "
            "any uncertainty notes. Return strictly valid JSON matching the schema."
        )
        config = types.GenerateContentConfig(
            system_instruction=ECOSORT_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=GeminiWasteAnalysisSchema,
            temperature=0.2,
        )

        last_exc: Exception | None = None
        for candidate_model in self._candidate_models():
            try:
                response = client.models.generate_content(
                    model=candidate_model,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                        prompt,
                    ],
                    config=config,
                )
                raw_text = getattr(response, "text", None) or ""
                return _parse_gemini_payload(raw_text)
            except GeminiServiceError as exc:
                last_exc = exc
                logger.warning("Model %s returned invalid structured output: %s", candidate_model, exc)
            except Exception as exc:
                last_exc = exc
                err_msg = str(exc)
                logger.warning("Gemini model %s failed: %s", candidate_model, err_msg)
                if "API_KEY_INVALID" in err_msg or "API key not valid" in err_msg:
                    break

        logger.error("All Gemini candidate models failed. Last error: %s", last_exc)
        raise GeminiServiceError(
            "Unable to complete AI image analysis at this time. Please try again shortly."
        ) from last_exc


def get_gemini_analyzer() -> GeminiWasteAnalyzer:
    """FastAPI dependency provider for GeminiWasteAnalyzer (easily overridable in tests)."""
    return GeminiWasteAnalyzer()
