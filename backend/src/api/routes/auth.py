"""
Auth Routes
=============
POST /api/v1/auth/signup  — Register with name, email, and password (returns session token)
POST /api/v1/auth/signin  — Email + password login (admin -> admin_token, student -> session_token)
POST /api/v1/auth/logout  — Invalidate session
GET  /api/v1/auth/me      — Get current authenticated user from session token
"""

import os
import re
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from src.auth.dependencies import get_current_user
from src.auth.session_manager import create_session, logout
from src.utils.checkpoint import (
    _get_connection,
    authenticate_user,
    create_user,
)
from src.utils.logger import get_logger

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
load_dotenv()
logger = get_logger(__name__)
router = APIRouter()

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@jklu.edu.in")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


def _validate_email_format(email: str) -> bool:
    return bool(re.match(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$", email.strip()))


def _validate_password_strength(password: str) -> Optional[str]:
    """Return error message if password is weak, else None."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    return None


# ---- Request / Response Models ----

class SignupRequest(BaseModel):
    name: str = Field(..., description="User full name")
    email: str = Field(..., description="User email address")
    password: str = Field(..., min_length=8, description="Account password (min 8 chars, letters + digits)")
    confirm_password: Optional[str] = Field(None, description="Confirm password")


class SigninRequest(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="Account password")


class AuthResponse(BaseModel):
    success: bool
    message: str
    session_token: Optional[str] = None
    admin_token: Optional[str] = None
    email: Optional[str] = None
    name: Optional[str] = None
    is_admin: bool = False


# ---- Endpoints ----

@router.post("/auth/signup", response_model=AuthResponse)
async def api_signup(request: SignupRequest):
    """Register a new user with email and password and immediately issue a session token."""
    name = request.name.strip()
    email = request.email.strip().lower()

    if not name:
        raise HTTPException(status_code=400, detail="Full name is required.")
    if not _validate_email_format(email):
        raise HTTPException(status_code=400, detail="Valid email address is required.")
    if request.confirm_password is not None and request.password != request.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    pw_err = _validate_password_strength(request.password)
    if pw_err:
        raise HTTPException(status_code=400, detail=pw_err)

    result = create_user(name, email, request.password, is_verified=True)
    if not result["success"]:
        raise HTTPException(status_code=409, detail=result["message"])

    token = create_session(email)
    return AuthResponse(
        success=True,
        message="Account created successfully.",
        session_token=token,
        email=email,
        name=name,
        is_admin=False,
    )


@router.post("/auth/signin", response_model=AuthResponse)
async def api_signin(request: SigninRequest):
    """
    Unified email + password sign-in endpoint.
    - Admin credentials -> returns admin_token directly.
    - Student credentials -> returns session_token directly.
    """
    email = request.email.strip().lower()

    if email == ADMIN_EMAIL.lower() and request.password == ADMIN_PASSWORD:
        logger.info(f"Admin login: {email}")
        return AuthResponse(
            success=True,
            message="Admin login successful.",
            admin_token="admin_verified",
            email=email,
            is_admin=True,
        )

    auth_result = authenticate_user(email, request.password)
    if not auth_result["success"]:
        raise HTTPException(status_code=401, detail=auth_result["message"])

    token = create_session(email)
    return AuthResponse(
        success=True,
        message="Sign-in successful.",
        session_token=token,
        email=email,
        name=auth_result.get("name", ""),
        is_admin=False,
    )


@router.post("/auth/logout", response_model=AuthResponse)
async def api_logout(x_session_token: Optional[str] = Header(None)):
    """Invalidate the current session."""
    if not x_session_token:
        raise HTTPException(status_code=401, detail="No session token provided")

    logout(x_session_token)
    return AuthResponse(success=True, message="Logged out successfully.")


@router.get("/auth/me")
async def api_me(email: str = Depends(get_current_user)):
    """Get current authenticated user info."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT name FROM users WHERE email = ?",
            (email,),
        )
        row = cur.fetchone()
        name = row[0] if row else ""
    finally:
        conn.close()

    return {"email": email, "name": name}
