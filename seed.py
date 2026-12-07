"""Seed demo accounts so both dashboards can be visited immediately.

Run: cd /app/backend && python seed.py

Idempotent — existing accounts are left untouched (their passwords are never
overwritten). No fake interviews: dashboards demonstrate real empty states until
real interviews are created through the UI.
"""

import asyncio

from lib.activity import record_activity
from lib.auth import hash_password
from lib.db import db, ensure_indexes
from models.user import UserDoc

DEMO_USERS = [
    {
        "full_name": "Demo Interviewer",
        "email": "interviewer@codepulse.ai",
        "password": "CodePulse@2025",
        "role": "interviewer",
    },
    {
        "full_name": "Demo Student",
        "email": "student@codepulse.ai",
        "password": "CodePulse@2025",
        "role": "student",
    },
]


async def seed() -> None:
    await ensure_indexes()
    for spec in DEMO_USERS:
        if await db.users.find_one({"email": spec["email"]}):
            print(f"- {spec['email']} already exists — skipped")
            continue
        user = UserDoc(
            full_name=spec["full_name"],
            email=spec["email"],
            password_hash=hash_password(spec["password"]),
            role=spec["role"],
        )
        await db.users.insert_one(user.model_dump())
        await record_activity(
            type="account_created",
            message=f"Account created as {spec['role'].title()}.",
            actor_id=user.id,
            actor_name=user.full_name,
            owner_id=user.id,
            student_email=spec["email"] if spec["role"] == "student" else None,
        )
        print(f"created {spec['role']}: {spec['email']} / {spec['password']}")


if __name__ == "__main__":
    asyncio.run(seed())
