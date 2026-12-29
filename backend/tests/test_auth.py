"""
Tests for Email + Password Authentication
==========================================
Covers: registration, bcrypt password hashing, duplicate account rejection,
direct sign-in, wrong password rejection, /auth/me, and /auth/logout.
"""

import os
import sqlite3
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def isolated_env(tmp_path):
    """Create isolated SQLite DB for auth tests."""
    db_path = str(tmp_path / "test_auth.db")
    with patch.dict(
        os.environ,
        {
            "SQLITE_DB_PATH": db_path,
        },
    ):
        from src.utils.checkpoint import _get_connection

        conn = _get_connection()
        conn.close()
        yield db_path


def test_signup_signin_me_and_logout(isolated_env):
    from src.api.main import app

    client = TestClient(app)

    # Register new account -> immediate session token (no OTP)
    res = client.post(
        "/api/v1/auth/signup",
        json={
            "name": "Prateek Goswami",
            "email": "prateek@jklu.edu.in",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["session_token"]
    assert data["email"] == "prateek@jklu.edu.in"

    # Password must be hashed (never plaintext)
    conn = sqlite3.connect(isolated_env)
    pw_hash = conn.execute(
        "SELECT password_hash FROM users WHERE email = ?", ("prateek@jklu.edu.in",)
    ).fetchone()[0]
    conn.close()
    assert pw_hash.startswith("$2")
    assert pw_hash != "Password123"

    # Duplicate registration must return 409
    dup = client.post(
        "/api/v1/auth/signup",
        json={
            "name": "Prateek Goswami",
            "email": "prateek@jklu.edu.in",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad = client.post(
        "/api/v1/auth/signin",
        json={"email": "prateek@jklu.edu.in", "password": "WrongPassword1"},
    )
    assert bad.status_code == 401

    # Valid email + password returns session token directly
    signin = client.post(
        "/api/v1/auth/signin",
        json={"email": "prateek@jklu.edu.in", "password": "Password123"},
    )
    assert signin.status_code == 200
    token = signin.json()["session_token"]
    assert token

    # /auth/me returns user details
    me = client.get("/api/v1/auth/me", headers={"x-session-token": token})
    assert me.status_code == 200
    assert me.json()["email"] == "prateek@jklu.edu.in"
    assert me.json()["name"] == "Prateek Goswami"

    # Logout invalidates session
    lo = client.post("/api/v1/auth/logout", headers={"x-session-token": token})
    assert lo.status_code == 200
    assert client.get("/api/v1/auth/me", headers={"x-session-token": token}).status_code == 401
