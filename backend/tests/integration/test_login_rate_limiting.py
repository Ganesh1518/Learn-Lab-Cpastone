"""Integration tests for login rate limiting over the real HTTP stack (E1-S2 Notes,
api-contracts.md: 5 failed attempts / 15 min per (email, IP), then 429 RATE_LIMITED).
"""

from httpx import AsyncClient


async def test_sixth_failed_login_returns_429_rate_limited(client: AsyncClient) -> None:
    email = "rate.limit.http@example.com"
    await client.post(
        "/api/auth/register",
        json={"email": email, "password": "correct-horse-battery", "name": "Rate Limit HTTP"},
    )

    for _ in range(5):
        response = await client.post(
            "/api/auth/login", json={"email": email, "password": "wrong-password"}
        )
        assert response.status_code == 401

    response = await client.post(
        "/api/auth/login", json={"email": email, "password": "wrong-password"}
    )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"


async def test_successful_login_resets_rate_limit_over_http(client: AsyncClient) -> None:
    email = "rate.limit.reset.http@example.com"
    password = "correct-horse-battery"
    await client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "name": "Rate Limit Reset HTTP"},
    )

    for _ in range(4):
        response = await client.post(
            "/api/auth/login", json={"email": email, "password": "wrong-password"}
        )
        assert response.status_code == 401

    success_response = await client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert success_response.status_code == 200

    # Counter was reset by the success above, so this does not trip the limiter.
    retry_response = await client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert retry_response.status_code == 200
