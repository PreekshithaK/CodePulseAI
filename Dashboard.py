"""Composite response for the student dashboard endpoint."""

from pydantic import BaseModel

from models.activity import ActivityItem
from models.interview import Interview
from models.user import UserPublic


class StudentDashboard(BaseModel):
    """Mirrors the TS `StudentDashboardData` interface."""

    profile: UserPublic
    upcoming: list[Interview]
    completed: list[Interview]
    invitations: list[Interview]
    activity: list[ActivityItem]
