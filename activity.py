"""Append an event to the activity log. Real events only — never synthetic entries."""

from lib.db import db
from models.activity import ActivityDoc


async def record_activity(**kwargs) -> None:
    await db.activities.insert_one(ActivityDoc(**kwargs).model_dump())
