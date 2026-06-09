import uuid
import pytest
from httpx import AsyncClient

from core import security
from models.user import User

class TestSecurity:
    def test_password_hash_and_verify(self):
        h = security.hash_password("super-secret-123")
        assert h != "super-secret-123"
        assert security.verify_password("super-secret-123", h)
        assert not security.verify_password("wrong", h)

    def test_token_roundtrip(self):
        token = security.create_access_token("user-42")
        assert security.decode_access_token(token) == "user-42"

    def test_decode_invalid_token_returns_none(self):
        assert security.decode_access_token("not.a.jwt") is None

@pytest.mark.asyncio
async def test_register_login_me_logout(anon_client: AsyncClient):

    r = await anon_client.post("/api/auth/register", json={
        "email": "alice@example.com", "password": "password123", "username": "alice"})
    assert r.status_code == 201, r.text
    assert r.json()["email"] == "alice@example.com"
    assert "access_token" in r.cookies

    me = await anon_client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    dup = await anon_client.post("/api/auth/register", json={
        "email": "alice@example.com", "password": "password123"})
    assert dup.status_code == 409

    out = await anon_client.post("/api/auth/logout")
    assert out.status_code == 200

    login = await anon_client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "password123"})
    assert login.status_code == 200

@pytest.mark.asyncio
async def test_register_short_password(anon_client: AsyncClient):
    r = await anon_client.post("/api/auth/register", json={
        "email": "bob@example.com", "password": "short"})
    assert r.status_code == 422

@pytest.mark.asyncio
async def test_login_wrong_password(anon_client: AsyncClient, db_session):
    db_session.add(User(email="carol@example.com", username="carol",
                        password_hash=security.hash_password("rightpassword")))
    await db_session.flush()
    bad = await anon_client.post("/api/auth/login", json={
        "email": "carol@example.com", "password": "wrongpassword"})
    assert bad.status_code == 401

@pytest.mark.asyncio
async def test_protected_route_requires_auth(anon_client: AsyncClient):

    assert (await anon_client.get("/api/users/me")).status_code == 401

    anon_client.cookies.set("access_token", "garbage")
    assert (await anon_client.get("/api/users/me")).status_code == 401

@pytest.mark.asyncio
async def test_valid_token_unknown_user(anon_client: AsyncClient):
    token = security.create_access_token(str(uuid.uuid4()))
    anon_client.cookies.set("access_token", token)
    assert (await anon_client.get("/api/users/me")).status_code == 401

from types import SimpleNamespace
from starlette.responses import Response
from api.routes import auth as auth_route

@pytest.mark.asyncio
async def test_auth_register_login_logout_direct(db_session):
    reg = auth_route.RegisterRequest(email="dan@example.com", password="password123", username="dan")
    user = await auth_route.register(reg, Response(), db_session)
    assert user.email == "dan@example.com"

    with pytest.raises(Exception):
        await auth_route.register(
            auth_route.RegisterRequest(email="x@e.com", password="short"), Response(), db_session)

    with pytest.raises(Exception):
        await auth_route.register(reg, Response(), db_session)

    logged = await auth_route.login(
        auth_route.LoginRequest(email="dan@example.com", password="password123"),
        Response(), db_session)
    assert logged.id == user.id

    with pytest.raises(Exception):
        await auth_route.login(
            auth_route.LoginRequest(email="dan@example.com", password="nope12345"),
            Response(), db_session)
    with pytest.raises(Exception):
        await auth_route.login(
            auth_route.LoginRequest(email="ghost@example.com", password="password123"),
            Response(), db_session)

    out = await auth_route.logout(Response())
    assert "message" in out

    me = await auth_route.get_me(user)
    assert me.id == user.id

@pytest.mark.asyncio
async def test_google_oauth_not_configured(monkeypatch):
    monkeypatch.setattr(auth_route.settings, "google_client_id", "")
    with pytest.raises(Exception):
        await auth_route.google_login()
    with pytest.raises(Exception):
        await auth_route.google_callback(code="x", db=None)

@pytest.mark.asyncio
async def test_google_login_redirect(monkeypatch):
    monkeypatch.setattr(auth_route.settings, "google_client_id", "test-client-id")
    resp = await auth_route.google_login()
    assert resp.status_code in (302, 307)
    assert "accounts.google.com" in resp.headers["location"]

@pytest.mark.asyncio
async def test_google_callback_success(monkeypatch, db_session):
    monkeypatch.setattr(auth_route.settings, "google_client_id", "cid")
    monkeypatch.setattr(auth_route.settings, "google_client_secret", "secret")

    class _Resp:
        status_code = 200
        def __init__(self, data): self._data = data
        def json(self): return self._data
        @property
        def text(self): return "ok"

    class _FakeClient:
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, data=None):
            return _Resp({"access_token": "ya29-token"})
        async def get(self, url, headers=None):
            return _Resp({"id": "google-123", "email": "eve@example.com", "name": "Eve"})

    monkeypatch.setattr(auth_route.httpx, "AsyncClient", lambda *a, **k: _FakeClient())
    redirect = await auth_route.google_callback(code="auth-code", db=db_session)
    assert redirect.status_code in (302, 307)

from api import dependencies as deps

def _req(cookies):
    return SimpleNamespace(cookies=cookies)

@pytest.mark.asyncio
async def test_get_current_user_branches(db_session):

    with pytest.raises(Exception):
        await deps.get_current_user(_req({}), db_session)

    with pytest.raises(Exception):
        await deps.get_current_user(_req({"access_token": "bad.token"}), db_session)

    tok = security.create_access_token(str(uuid.uuid4()))
    with pytest.raises(Exception):
        await deps.get_current_user(_req({"access_token": tok}), db_session)

    u = User(email="frank@example.com", username="frank")
    db_session.add(u)
    await db_session.flush()
    tok2 = security.create_access_token(u.id)
    got = await deps.get_current_user(_req({"access_token": tok2}), db_session)
    assert got.id == u.id
