"""Authentication, profile, and ownership tests."""

from typing import Any


def _register(client: Any, email: str = "maya@example.com", name: str = "Maya Lin"):
    return client.post(
        "/api/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
        },
    )


def test_register_login_me_and_logout(client: Any):
    res = _register(client)
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["email"] == "maya@example.com"
    assert data["user"]["full_name"] == "Maya Lin"
    assert data["access_token"]

    token = data["access_token"]
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "maya@example.com"

    # Duplicate registration fails with 409
    dup_res = _register(client)
    assert dup_res.status_code == 409

    # Wrong password fails with 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "maya@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    good_login = client.post(
        "/api/auth/login",
        json={"email": "maya@example.com", "password": "StrongPassword123!"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["access_token"]

    # Logout clears cookie and returns 200
    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200


def test_protected_endpoints_reject_unauthenticated_requests(client: Any):
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/analyses").status_code == 401
    assert client.get("/api/dashboard/stats").status_code == 401


def test_profile_update_and_password_change(client: Any):
    reg = _register(client, email="alex@example.com", name="Alex Rivera").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    prof_get = client.get("/api/profile", headers=headers)
    assert prof_get.status_code == 200
    assert prof_get.json()["theme"] == "light"

    prof_put = client.put(
        "/api/profile",
        headers=headers,
        json={
            "full_name": "Alex R.",
            "location_region": "Oregon, US",
            "preferences": {"compost_access": "backyard"},
            "theme": "eco",
            "notifications_enabled": False,
        },
    )
    assert prof_put.status_code == 200
    updated = prof_put.json()
    assert updated["full_name"] == "Alex R."
    assert updated["location_region"] == "Oregon, US"
    assert updated["preferences"]["compost_access"] == "backyard"
    assert updated["theme"] == "eco"
    assert updated["notifications_enabled"] is False

    pw_res = client.put(
        "/api/auth/password",
        headers=headers,
        json={
            "current_password": "StrongPassword123!",
            "new_password": "NewStrongPassword456!",
            "confirm_new_password": "NewStrongPassword456!",
        },
    )
    assert pw_res.status_code == 200

    relogin = client.post(
        "/api/auth/login",
        json={"email": "alex@example.com", "password": "NewStrongPassword456!"},
    )
    assert relogin.status_code == 200
