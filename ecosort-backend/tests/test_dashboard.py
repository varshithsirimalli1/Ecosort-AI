"""Dashboard statistics, EcoScore calculations, and education endpoint tests."""

from typing import Any

from tests.conftest import make_test_image_bytes


def _auth_headers(client: Any, email: str = "eco@example.com") -> dict[str, str]:
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Eco Tester",
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_ecoscore_only_increases_after_explicit_action_confirmation(client: Any):
    headers = _auth_headers(client)
    img_bytes = make_test_image_bytes("PNG")

    # Generating an AI analysis alone must NOT award EcoScore points
    analysis = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("greens.png", img_bytes, "image/png")},
    ).json()

    stats_before = client.get("/api/dashboard/stats", headers=headers).json()
    assert stats_before["total_analyses"] == 1
    assert stats_before["ecoscore"] == 0
    assert stats_before["confirmed_actions_total"] == 0

    # Pending action must NOT award EcoScore points
    pending_act = client.post(
        "/api/actions",
        headers=headers,
        json={
            "analysis_id": analysis["id"],
            "action_type": "composting",
            "action_description": "Compost separated lettuce leaves",
            "status": "pending",
        },
    ).json()
    stats_pending = client.get("/api/dashboard/stats", headers=headers).json()
    assert stats_pending["ecoscore"] == 0

    # Confirming the action (+10 for composting) + adding prevention (+15)
    client.put(
        f"/api/actions/{pending_act['id']}",
        headers=headers,
        json={"status": "completed"},
    )
    client.post(
        "/api/actions",
        headers=headers,
        json={
            "analysis_id": analysis["id"],
            "action_type": "prevention",
            "action_description": "Store greens in crisper drawer with breathable towel",
            "status": "completed",
        },
    )

    stats_after = client.get("/api/dashboard/stats", headers=headers).json()
    assert stats_after["ecoscore"] == 25
    assert stats_after["composting_actions_confirmed"] == 1
    assert stats_after["prevention_actions_confirmed"] == 1
    assert stats_after["confirmed_actions_total"] == 2

    recent = client.get("/api/dashboard/recent", headers=headers)
    assert recent.status_code == 200
    assert len(recent.json()) == 1


def test_education_and_health_endpoints(client: Any):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    cats = client.get("/api/education/categories")
    assert cats.status_code == 200
    assert cats.json()["total"] == 8

    topics = client.get("/api/education/topics")
    assert topics.status_code == 200
    assert topics.json()["total"] == 7
