"""Pytest fixtures providing an in-memory ORM session (no SQLite) and mocked Gemini analyzer."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import io
import operator
import os
import sys
from typing import Any, Dict, List, Type
import uuid

import httpx
from PIL import Image
import pytest
from sqlalchemy.sql import operators
from sqlalchemy.sql.elements import BinaryExpression, BooleanClauseList
from sqlalchemy.sql.functions import Function

# Ensure ecosort-backend root is importable
BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app.database import get_db
from app.models.action import WasteAction
from app.models.analysis import WasteAnalysis
from app.models.profile import UserPreference, UserProfile
from app.models.user import User
from app.schemas.analysis import GeminiWasteAnalysisSchema
from app.services.gemini_service import GeminiWasteAnalyzer, get_gemini_analyzer
import main


class _ScalarResult:
    def __init__(self, rows: List[Any]) -> None:
        self._rows = rows

    def all(self) -> List[Any]:
        return list(self._rows)

    def scalar_one_or_none(self) -> Any:
        return self._rows[0] if self._rows else None

    def scalar_one(self) -> Any:
        return self._rows[0]


class _ExecuteResult:
    def __init__(self, rows: List[Any], is_scalar_value: bool = False) -> None:
        self._rows = rows
        self._is_scalar_value = is_scalar_value

    def scalars(self) -> _ScalarResult:
        return _ScalarResult(self._rows)

    def scalar_one_or_none(self) -> Any:
        return self._rows[0] if self._rows else None

    def scalar_one(self) -> Any:
        return self._rows[0]


class InMemoryOrmSession:
    """Lightweight in-memory SQLAlchemy-compatible session for isolated tests without SQLite."""

    def __init__(self, store: Dict[Type[Any], List[Any]]) -> None:
        self.store = store
        self._pending_add: List[Any] = []
        self._pending_delete: List[Any] = []

    def add(self, obj: Any) -> None:
        if obj not in self._pending_add:
            self._pending_add.append(obj)

    def delete(self, obj: Any) -> None:
        self._pending_delete.append(obj)

    def _populate_defaults(self, obj: Any) -> None:
        now = datetime.now(timezone.utc)
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()
        if hasattr(obj, "created_at") and getattr(obj, "created_at", None) is None:
            obj.created_at = now
        if hasattr(obj, "updated_at"):
            obj.updated_at = now
        if isinstance(obj, UserProfile) and obj.preferences is None:
            obj.preferences = {}
        if isinstance(obj, UserPreference):
            if obj.notifications_enabled is None:
                obj.notifications_enabled = True
            if obj.theme is None:
                obj.theme = "light"
        if isinstance(obj, WasteAnalysis) and obj.confidence is None:
            obj.confidence = "low"
        if isinstance(obj, WasteAction) and obj.status is None:
            obj.status = "pending"

    def flush(self) -> None:
        for obj in self._pending_add:
            self._populate_defaults(obj)
            bucket = self.store.setdefault(type(obj), [])
            if obj not in bucket:
                bucket.append(obj)
        self._pending_add.clear()

        for obj in self._pending_delete:
            bucket = self.store.get(type(obj), [])
            if obj in bucket:
                bucket.remove(obj)
            # Simulate cascade deletion for WasteAnalysis -> WasteAction
            if isinstance(obj, WasteAnalysis):
                for act in self.store.get(WasteAction, []):
                    if act.analysis_id == obj.id:
                        act.analysis_id = None
        self._pending_delete.clear()

    def commit(self) -> None:
        self.flush()

    def rollback(self) -> None:
        self._pending_add.clear()
        self._pending_delete.clear()

    def refresh(self, obj: Any) -> None:
        self._populate_defaults(obj)

    def close(self) -> None:
        pass

    def _eval_expr(self, expr: Any, row: Any) -> bool:
        if expr is None:
            return True
        if isinstance(expr, BooleanClauseList):
            if expr.operator is operators.and_:
                return all(self._eval_expr(c, row) for c in expr.clauses)
            if expr.operator is operators.or_:
                return any(self._eval_expr(c, row) for c in expr.clauses)
        if isinstance(expr, BinaryExpression):
            col_name = getattr(expr.left, "key", None) or getattr(expr.left, "name", None)
            row_val = getattr(row, col_name)
            rhs = getattr(expr.right, "value", expr.right)
            op = expr.operator
            if op in (operator.eq, operators.eq):
                return row_val == rhs
            if op in (operator.ne, operators.ne):
                return row_val != rhs
            if op in (operator.ge, operators.ge):
                return row_val >= rhs
            if op in (operator.le, operators.le):
                return row_val <= rhs
            if op in (operator.gt, operators.gt):
                return row_val > rhs
            if op in (operator.lt, operators.lt):
                return row_val < rhs
            if op is operators.ilike_op:
                needle = str(rhs).strip("%").lower()
                return needle in str(row_val or "").lower()
        return True

    def execute(self, statement: Any) -> _ExecuteResult:
        columns = list(statement.inner_columns)
        first_col = columns[0]
        is_count = isinstance(first_col, Function) and first_col.name.lower() == "count"

        if is_count:
            entity = statement.column_descriptions[0]["entity"]
            if entity is None:
                # Derive model from count(Model.id)
                arg = list(first_col.clauses)[0]
                entity = arg.table.entity if hasattr(arg, "table") else None
            # Fallback lookup by table name
            if entity is None:
                from_table = statement.get_final_froms()[0].name
                table_map = {
                    "users": User,
                    "user_profiles": UserProfile,
                    "user_preferences": UserPreference,
                    "waste_analyses": WasteAnalysis,
                    "waste_actions": WasteAction,
                }
                entity = table_map[from_table]
        else:
            entity = statement.column_descriptions[0]["entity"]

        rows = list(self.store.get(entity, []))
        if statement.whereclause is not None:
            rows = [r for r in rows if self._eval_expr(statement.whereclause, r)]

        if is_count:
            return _ExecuteResult([len(rows)], is_scalar_value=True)

        # Apply simple ORDER BY
        order_clauses = list(statement._order_by_clauses)
        for clause in reversed(order_clauses):
            desc = getattr(clause, "modifier", None) is operators.desc_op
            elem = getattr(clause, "element", clause)
            col_name = getattr(elem, "key", None) or getattr(elem, "name", None)
            if col_name:
                rows.sort(key=lambda r: getattr(r, col_name), reverse=desc)

        if statement._offset is not None:
            rows = rows[int(statement._offset) :]
        if statement._limit is not None:
            rows = rows[: int(statement._limit)]

        return _ExecuteResult(rows)


def build_valid_sample_ai_payload() -> Dict[str, Any]:
    """Return a realistic structured Gemini response matching the EcoSort schema."""
    return {
        "identification": {
            "item_name": "Wilted Lettuce Leaves and Plastic Salad Clamshell",
            "description": "Slightly wilted leafy greens alongside a clear rigid plastic container.",
            "confidence": "high",
        },
        "classification": {
            "category": "Mixed Waste",
            "reason": "Contains both organic vegetable scraps and recyclable food packaging.",
        },
        "food_safety": {
            "status": "caution_advised",
            "advice": "Visual inspection cannot confirm freshness or temperature history. Discard spoiled greens safely.",
        },
        "waste_prevention": [
            "Store leafy greens wrapped in a breathable paper towel inside the crisper drawer.",
            "Buy smaller salad portions aligned with your weekly meal plan.",
        ],
        "reuse_options": [
            "Crisp mildly wilted leaves briefly in cold water only if properly stored and unspoiled.",
            "Use clean, intact vegetable trimmings in homemade vegetable broth.",
        ],
        "composting": {
            "suitable": "yes",
            "guidance": [
                "Separate all plant leaves from the plastic container before composting.",
                "Balance green vegetable scraps with dry brown leaves or shredded plain cardboard.",
            ],
        },
        "recycling": {
            "materials": ["Clear rigid PET plastic container"],
            "guidance": [
                "Empty food residue and lightly rinse the plastic clamshell.",
                "Verify accepted plastic resin numbers with your local municipal recycling program.",
            ],
        },
        "disposal": [
            "Place any soiled stickers or non-recyclable film seals in general waste.",
        ],
        "environmental_impact": [
            "Diverting organic greens from landfills avoids anaerobic methane generation.",
            "Rinsing packaging reduces contamination in household recycling streams.",
        ],
        "additional_tips": [
            "Place older produce toward the front of the refrigerator shelf so it is used first.",
        ],
        "uncertainty_notes": [
            "Plastic resin code is not fully readable from the photo; confirm locally before recycling.",
        ],
    }


class MockGeminiAnalyzer(GeminiWasteAnalyzer):
    """Mocked Gemini analyzer returning deterministic structured output without live API calls."""

    def __init__(self, payload: Dict[str, Any] | None = None, error: Exception | None = None) -> None:
        super().__init__(api_key="test-key", model_name="gemini-2.5-flash")
        self.payload = payload if payload is not None else build_valid_sample_ai_payload()
        self.error = error

    def analyze_image(self, image_bytes: bytes, mime_type: str) -> GeminiWasteAnalysisSchema:
        if self.error is not None:
            raise self.error
        return GeminiWasteAnalysisSchema.model_validate(self.payload)


def make_test_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (48, 48)) -> bytes:
    """Generate real valid image bytes using Pillow."""
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(22, 163, 74))
    img.save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture()
def db_store() -> Dict[Type[Any], List[Any]]:
    return {
        User: [],
        UserProfile: [],
        UserPreference: [],
        WasteAnalysis: [],
        WasteAction: [],
    }


class SyncASGITestClient:
    """Synchronous wrapper around httpx.AsyncClient + ASGITransport compatible with all httpx/starlette versions."""

    def __init__(self, app: Any) -> None:
        self._app = app
        self.cookies = httpx.Cookies()

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async def _send() -> httpx.Response:
            transport = httpx.ASGITransport(app=self._app)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://testserver",
                cookies=self.cookies,
            ) as async_client:
                response = await async_client.request(method, url, **kwargs)
                self.cookies.update(async_client.cookies)
                return response

        return asyncio.run(_send())

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture()
def client(db_store: Dict[Type[Any], List[Any]]):
    def override_get_db():
        session = InMemoryOrmSession(db_store)
        try:
            yield session
        finally:
            session.close()

    mock_analyzer = MockGeminiAnalyzer()
    main.app.dependency_overrides[get_db] = override_get_db
    main.app.dependency_overrides[get_gemini_analyzer] = lambda: mock_analyzer

    yield SyncASGITestClient(main.app)

    main.app.dependency_overrides.clear()
