from app.core.security import hash_password, verify_password


def test_password_hashing():
    encoded = hash_password("a-long-test-password")
    assert encoded != "a-long-test-password"
    assert verify_password("a-long-test-password", encoded)
    assert not verify_password("wrong-password", encoded)


async def test_health_endpoint(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["application"] == "Dispatch"


async def test_registration_and_login(client):
    payload = {
        "organization_name": "Acme Support",
        "full_name": "Test Admin",
        "email": "admin@example.com",
        "password": "a-very-long-password",
    }
    registered = await client.post("/api/v1/auth/register", json=payload)
    assert registered.status_code == 201
    login = await client.post("/api/v1/auth/login", json={
        "email": payload["email"], "password": payload["password"]
    })
    assert login.status_code == 200
    assert "access_token" in login.json()
    assert "refresh_token" in login.json()
