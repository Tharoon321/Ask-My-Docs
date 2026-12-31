"""Signing up, logging in and staying logged in."""

import pytest
from sqlalchemy import select, update

from app.core import config
from app.core.database import Database, LoginSession, User
from app.services import accounts
from tests.conftest import PASSWORD

LOGIN = {"username": "alice", "password": PASSWORD}


def test_sign_up_logs_you_in(client):
    assert client.get("/api/me").json() == {"username": "alice"}


def test_log_in_with_the_right_password(client, new_visitor):
    browser = new_visitor()
    assert browser.post("/api/login", json=LOGIN).status_code == 200
    assert browser.get("/api/me").json() == {"username": "alice"}


def test_usernames_ignore_capital_letters(client, new_visitor):
    response = new_visitor().post("/api/login", json={**LOGIN, "username": "ALICE"})
    assert response.status_code == 200
    response = new_visitor().post("/api/signup", json={**LOGIN, "username": "Alice"})
    assert response.json()["detail"] == "That username is taken."


def test_wrong_password_and_unknown_user_look_the_same(client, new_visitor):
    wrong = new_visitor().post("/api/login", json={**LOGIN, "password": "wrong"})
    unknown = new_visitor().post("/api/login", json={**LOGIN, "username": "nobody"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_log_out_ends_the_session_on_the_server(client):
    stolen = client.cookies.get("__Host-session")
    client.post("/api/logout")
    response = client.get("/api/me", headers={"Cookie": f"__Host-session={stolen}"})
    assert response.status_code == 401


def test_expired_session_is_refused(client):
    with Database.begin() as db:
        db.execute(update(LoginSession).values(expires_at=1))
    assert client.get("/api/me").status_code == 401


@pytest.mark.parametrize(
    "password", ["short", "alice loves gardening", "aaaaaaaaaaaaaaaa"]
)
def test_weak_passwords_are_refused(new_visitor, password):
    response = new_visitor().post("/api/signup", json={**LOGIN, "password": password})
    assert response.status_code == 422


def test_invite_code_is_required_when_set(new_visitor, monkeypatch):
    monkeypatch.setattr(config, "SIGNUP_CODE", "blue-door")
    browser = new_visitor()
    assert browser.post("/api/signup", json=LOGIN).status_code == 422
    assert browser.post("/api/signup", json={**LOGIN, "code": "x"}).status_code == 422
    response = browser.post("/api/signup", json={**LOGIN, "code": "blue-door"})
    assert response.status_code == 200


def test_database_never_holds_the_password_or_the_cookie(client):
    cookie = client.cookies.get("__Host-session")
    with Database() as db:
        password_hash = db.scalar(select(User.password_hash))
        token_hash = db.scalar(select(LoginSession.token_hash))
    assert password_hash.startswith("$argon2id$")
    assert PASSWORD not in password_hash
    assert token_hash == accounts.hash_token(cookie) != cookie
