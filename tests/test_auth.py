import time

import jwt
import pytest


@pytest.mark.parametrize(
    ("method", "path"),
    [("POST", "/forward"), ("GET", "/history"), ("DELETE", "/history"), ("GET", "/stats")],
)
def test_requires_token(client, method, path):
    response = client.request(method, path)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_bad_credentials(client):
    login = {"username": "admin", "password": "wrong"}
    assert client.post("/auth/token", json=login).status_code == 401


def test_expired_invalid_and_foreign_tokens(client):
    def status(token):
        return client.get("/stats", headers={"Authorization": f"Bearer {token}"}).status_code

    def sign(username, seconds):
        return jwt.encode(
            {"sub": username, "exp": time.time() + seconds}, "test" * 10, algorithm="HS256"
        )

    assert status("invalid") == 401
    assert status(sign("admin", -60)) == 401
    assert status(sign("someone-else", 60)) == 403


def test_validation_does_not_echo_password(client):
    password = "sensitive" * 40
    response = client.post("/auth/token", json={"username": "admin", "password": password})
    assert response.status_code == 422
    assert password not in response.text
