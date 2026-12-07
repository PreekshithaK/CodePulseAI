"""Registration, login, logout and who-am-i. Sessions are opaque tokens in httpOnly cookies."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from lib.activity import record_activity
from lib.auth import (
    SESSION_COOKIE,
    create_session,
    get_current_user,
    hash_password,
    set_session_cookie,
    verify_password,
)
from lib.db import db
from models.user import UserCreate, UserDoc, UserLogin, UserPublic
from pymongo.errors import DuplicateKeyError

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=201)
async def register(payload: UserCreate, response: Response) -> UserPublic:
    """Create an account (duplicate emails rejected), sign the user in, return the profile."""
    email = payload.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Try logging in instead.",
        )

    user = UserDoc(
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    try:
        await db.users.insert_one(user.model_dump())
    except DuplicateKeyError:  # a concurrent registration won the race — same answer
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Try logging in instead.",
        )

    await record_activity(
        type="account_created",
        message=f"Account created as {payload.role.title()}.",
        actor_id=user.id,
        actor_name=user.full_name,
        owner_id=user.id,
        student_email=email if payload.role == "student" else None,
    )

    set_session_cookie(response, await create_session(user.id))
    return UserPublic(**user.model_dump())


@router.post("/login", response_model=UserPublic)
async def login(payload: UserLogin, response: Response) -> UserPublic:
    """Verify credentials and start a session. Wrong email/password is one generic 401."""
    email = payload.email.lower().strip()
    doc = await db.users.find_one({"email": email})
    if not doc or not verify_password(payload.password, doc["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    user = UserDoc(**doc)
    set_session_cookie(response, await create_session(user.id))
    return UserPublic(**user.model_dump())


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response) -> None:
    """Delete the server-side session and clear the cookie."""
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        await db.sessions.delete_one({"id": token})
    response.delete_cookie(key=SESSION_COOKIE, path="/")


@router.get("/me", response_model=UserPublic)
async def me(user: UserDoc = Depends(get_current_user)) -> UserPublic:
    """Who am I? 401 when there is no valid session cookie."""
    return UserPublic(**user.model_dump())
