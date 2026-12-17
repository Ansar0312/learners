from tests.conftest import register


def test_register_success(client):
    r = client.post("/api/auth/register", json={"username": "new_user", "password": "secret123"})
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["username"] == "new_user"
    assert body["access_token"]
    assert "password" not in str(body)


def test_register_duplicate_username_case_insensitive(client):
    register(client, "Dias")
    r = client.post("/api/auth/register", json={"username": "dias", "password": "secret123"})
    assert r.status_code == 409


def test_register_invalid_input(client):
    r = client.post("/api/auth/register", json={"username": "a!", "password": "123"})
    assert r.status_code == 422


def test_login_success(client):
    register(client, "aigerim", "secret123")
    r = client.post("/api/auth/login", json={"username": "aigerim", "password": "secret123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["username"] == "aigerim"


def test_login_wrong_password(client):
    register(client, "aigerim", "secret123")
    r = client.post("/api/auth/login", json={"username": "aigerim", "password": "wrong-pass"})
    assert r.status_code == 401


def test_protected_request_without_token_rejected(client):
    assert client.get("/api/sessions").status_code == 401
    assert client.post("/api/sessions", json={}).status_code == 401


def test_protected_request_with_invalid_token_rejected(client):
    r = client.get("/api/sessions", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


def test_password_is_stored_as_argon2_hash(client, db):
    from app.models import User

    register(client, "hashcheck", "secret123")
    user = db.query(User).filter_by(username="hashcheck").one()
    assert user.password_hash.startswith("$argon2")
    assert "secret123" not in user.password_hash
