"""Authentication primitives: bcrypt password hashing + opaque httpOnly session cookies."""

import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException, Request, Response
from passlib.context import CryptContext

from lib.dates import as_utc, utc_now
from lib.db import db
from models.user import Role, UserDoc

SESSION_COOKIE = "codepulse_session"
SESSION_TTL = timedelta(days=7)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """One-way bcrypt hash — the plain password is never stored."""
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return pwd_context.verify(password, password_hash)
    except Exception:  # malformed hash in the DB — treat as a failed login
        return False


async def create_session(user_id: str) -> str:
    """Server-side session: a random opaque token in an httpOnly cookie, state in Mongo."""
    token = secrets.token_urlsafe(32)
    await db.sessions.insert_one(
        {
            "id": token,
            "user_id": user_id,
            "created_at": utc_now(),
            "expires_at": utc_now() + SESSION_TTL,
        }
    )
    return token


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,  # invisible to JavaScript — XSS cannot steal it
        samesite="lax",
        path="/",
    )


async def get_current_user(request: Request) -> UserDoc:
    """FastAPI dependency: resolve the session cookie to the logged-in user, else 401."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Not signed in.")
    session = await db.sessions.find_one({"id": token})
    if not session or as_utc(session["expires_at"]) < utc_now():
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")
    user_doc = await db.users.find_one({"id": session["user_id"]})
    if not user_doc:
        raise HTTPException(status_code=401, detail="Account no longer exists.")
    return UserDoc(**user_doc)


def require_role(role: Role):
    """Dependency factory for role-gated routes: 403 when the role does not match."""

    async def dependency(user: UserDoc = Depends(get_current_user)) -> UserDoc:
        if user.role != role:
            raise HTTPException(status_code=403, detail=f"This area is restricted to {role} accounts.")
        return user

    return dependency
