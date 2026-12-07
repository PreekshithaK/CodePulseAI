"""Append-only activity log — feeds the "recent activity" panels with real events only."""

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

ActivityType = Literal[
    "account_created",
    "interview_created",
    "invitation_accepted",
    "invitation_declined",
]


class ActivityDoc(BaseModel):
    """activities collection document."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    type: ActivityType
    message: str
    actor_id: str
    actor_name: str
    owner_id: str  # whose feed this appears in (the interviewer, or the user themself)
    student_email: str | None = None  # set when the event also concerns a student
    interview_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ActivityItem(BaseModel):
    """Public response shape (mirrors the TS `ActivityItem` interface)."""

    id: str
    type: ActivityType
    message: str
    actor_name: str
    created_at: datetime
