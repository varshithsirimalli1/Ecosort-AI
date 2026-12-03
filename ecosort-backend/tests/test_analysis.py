"""AI waste analysis, image validation, Gemini error handling, and history ownership tests."""

from typing import Any

from app.services.gemini_service import (
    GeminiServiceError,
    _parse_gemini_payload,
    _sanitize_model_name,
    get_gemini_analyzer,
)
import main
from tests.conftest import MockGeminiAnalyzer, make_test_image_bytes


def _auth_headers(client: Any, email: str = "tester@example.com") -> dict[str, str]:
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_analyze_valid_image_persists_and_returns_structured_json(client: Any):
    headers = _auth_headers(client)
    img_bytes = make_test_image_bytes("PNG")

    res = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("salad.png", img_bytes, "image/png")},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["item_name"] == "Wilted Lettuce Leaves and Plastic Salad Clamshell"
    assert body["waste_category"] == "Mixed Waste"
    assert body["confidence"] == "high"
    assert body["ai_result"]["food_safety"]["status"] == "caution_advised"
    assert len(body["ai_result"]["waste_prevention"]) >= 1

    # Verify saved in history
    hist = client.get("/api/analyses", headers=headers)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1
    analysis_id = hist.json()["items"][0]["id"]

    # Fetch detail
    detail = client.get(f"/api/analyses/{analysis_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == analysis_id


def test_invalid_and_spoofed_files_rejected(client: Any):
    headers = _auth_headers(client, email="files@example.com")

    # Unsupported extension
    res_txt = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert res_txt.status_code == 400

    # Spoofed .jpg containing non-image bytes
    res_spoof = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("fake.jpg", b"not actually a jpeg image", "image/jpeg")},
    )
    assert res_spoof.status_code == 400

    # Empty file
    res_empty = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert res_empty.status_code == 400


def test_oversized_image_rejected(client: Any):
    headers = _auth_headers(client, email="bigfile@example.com")
    oversized = b"0" * (8 * 1024 * 1024 + 1024)
    res = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("huge.png", oversized, "image/png")},
    )
    assert res.status_code == 413


def test_invalid_gemini_response_handling(client: Any):
    headers = _auth_headers(client, email="geminierr@example.com")
    img_bytes = make_test_image_bytes("JPEG")

    # Test raw parser with invalid JSON
    try:
        _parse_gemini_payload("{not-json")
        assert False, "Expected GeminiServiceError"
    except GeminiServiceError:
        pass

    # Test endpoint returning 502 on GeminiServiceError
    main.app.dependency_overrides[get_gemini_analyzer] = lambda: MockGeminiAnalyzer(
        error=GeminiServiceError("AI response was not valid JSON.")
    )
    res = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("food.jpg", img_bytes, "image/jpeg")},
    )
    assert res.status_code == 502


def test_model_name_sanitization():
    assert _sanitize_model_name("gem=ini-3.5-flash-lite") == "gemini-3.5-flash-lite"
    assert _sanitize_model_name("  gemini-3.6-flash  ") == "gemini-3.6-flash"
    assert _sanitize_model_name("") == "gemini-3.5-flash-lite"


def test_user_cannot_access_or_delete_another_users_analysis(client: Any):
    user1_headers = _auth_headers(client, email="owner@example.com")
    user2_headers = _auth_headers(client, email="other@example.com")
    img_bytes = make_test_image_bytes("WEBP")

    created = client.post(
        "/api/analyze",
        headers=user1_headers,
        files={"file": ("peels.webp", img_bytes, "image/webp")},
    ).json()
    analysis_id = created["id"]

    # User 2 sees empty history and gets 404 on User 1's analysis
    assert client.get("/api/analyses", headers=user2_headers).json()["total"] == 0
    assert client.get(f"/api/analyses/{analysis_id}", headers=user2_headers).status_code == 404
    assert client.delete(f"/api/analyses/{analysis_id}", headers=user2_headers).status_code == 404

    # Owner can delete it
    assert client.delete(f"/api/analyses/{analysis_id}", headers=user1_headers).status_code == 200
    assert client.get(f"/api/analyses/{analysis_id}", headers=user1_headers).status_code == 404
