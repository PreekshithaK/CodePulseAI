"""Student dashboard: profile plus interview lists derived from invitations
addressed to the student's email. Empty lists are real — Phase 1 seeds none."""

from fastapi import APIRouter, Depends

from lib.auth import require_role
from lib.dates import as_utc, utc_now
from lib.db import db
from models.activity import ActivityItem
from models.dashboard import StudentDashboard
from models.interview import Interview
from models.user import UserDoc, UserPublic

router = APIRouter(prefix="/student", tags=["student"])


@router.get("/dashboard", response_model=StudentDashboard)
async def student_dashboard(user: UserDoc = Depends(require_role("student"))) -> StudentDashboard:
    """Everything the student dashboard renders, computed server-side in one call."""
    docs = await db.interviews.find({"candidate_email": user.email}).to_list(1000)
    now = utc_now()

    accepted, pending = [], []
    for doc in docs:
        doc["scheduled_at"] = as_utc(doc["scheduled_at"])
        if doc["candidate_status"] == "accepted":
            accepted.append(doc)
        elif doc["candidate_status"] == "pending":
            pending.append(doc)

    accepted.sort(key=lambda d: d["scheduled_at"])
    upcoming = [d for d in accepted if d["scheduled_at"] >= now]
    completed = [d for d in accepted if d["scheduled_at"] < now]
    completed.reverse()  # most recently held first
    invitations = sorted(pending, key=lambda d: d["scheduled_at"])

    activity_docs = await db.activities.find({"student_email": user.email}).sort("created_at", -1).to_list(20)
    activity = []
    for doc in activity_docs:
        doc["created_at"] = as_utc(doc["created_at"])
        activity.append(ActivityItem(**doc))

    return StudentDashboard(
        profile=UserPublic(**user.model_dump()),
        upcoming=[Interview(**d) for d in upcoming],
        completed=[Interview(**d) for d in completed],
        invitations=[Interview(**d) for d in invitations],
        activity=activity,
    )
