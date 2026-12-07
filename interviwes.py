"""Interviewer-owned interview records (create/list/stats/activity) plus the
student-side invitation response. Phase 1 stores scheduling metadata only —
no rooms, editors, code execution or AI."""

from fastapi import APIRouter, Depends, HTTPException
from pymongo import ReturnDocument

from lib.activity import record_activity
from lib.auth import require_role
from lib.dates import as_utc, utc_now
from lib.db import db
from models.activity import ActivityItem
from models.interview import Interview, InterviewCreate, InterviewStats, RespondBody
from models.user import UserDoc

router = APIRouter(prefix="/interviews", tags=["interviews"])

DATETIME_FIELDS = ("scheduled_at", "created_at", "updated_at")


def _serialise(doc: dict) -> Interview:
    """Rebuild an Interview from BSON, normalising naive datetimes to aware UTC and
    deriving `phase` against the server clock."""
    data = dict(doc)
    for key in DATETIME_FIELDS:
        if data.get(key) is not None:
            data[key] = as_utc(data[key])
    interview = Interview(**data)
    interview.phase = "upcoming" if interview.scheduled_at >= utc_now() else "completed"
    return interview


@router.get("", response_model=list[Interview])
async def list_interviews(user: UserDoc = Depends(require_role("interviewer"))) -> list[Interview]:
    """All interviews scheduled by the logged-in interviewer, newest first."""
    docs = await db.interviews.find({"interviewer_id": user.id}).sort("created_at", -1).to_list(500)
    return [_serialise(d) for d in docs]


@router.get("/stats", response_model=InterviewStats)
async def interview_stats(user: UserDoc = Depends(require_role("interviewer"))) -> InterviewStats:
    """Dashboard counts, computed server-side against the pod's UTC clock."""
    docs = await db.interviews.find({"interviewer_id": user.id}).to_list(2000)
    now = utc_now()
    active = [d for d in docs if d.get("candidate_status") != "declined"]
    return InterviewStats(
        total_interviews=len(docs),
        upcoming_interviews=sum(1 for d in active if as_utc(d["scheduled_at"]) >= now),
        completed_interviews=sum(1 for d in active if as_utc(d["scheduled_at"]) < now),
        total_candidates=len({d["candidate_email"] for d in docs}),
    )


@router.get("/activity", response_model=list[ActivityItem])
async def interview_activity(user: UserDoc = Depends(require_role("interviewer"))) -> list[ActivityItem]:
    """Real events (schedules, responses) for the logged-in interviewer, newest first."""
    docs = await db.activities.find({"owner_id": user.id}).sort("created_at", -1).to_list(20)
    items = []
    for doc in docs:
        doc["created_at"] = as_utc(doc["created_at"])
        items.append(ActivityItem(**doc))
    return items


@router.post("", response_model=Interview, status_code=201)
async def create_interview(
    payload: InterviewCreate, user: UserDoc = Depends(require_role("interviewer"))
) -> Interview:
    """Schedule an interview. The named candidate sees it as a pending invitation."""
    interview = Interview(
        title=payload.title.strip(),
        candidate_email=payload.candidate_email.lower().strip(),
        scheduled_at=as_utc(payload.scheduled_at),  # naive input is treated as UTC
        duration_minutes=payload.duration_minutes,
        difficulty=payload.difficulty,
        language=payload.language,
        notes=payload.notes,
        interviewer_id=user.id,
        interviewer_name=user.full_name,
    )
    await db.interviews.insert_one(interview.model_dump(exclude={"phase"}))

    when = interview.scheduled_at.strftime("%d %b %Y, %H:%M UTC")
    await record_activity(
        type="interview_created",
        message=f"Scheduled '{interview.title}' for {interview.candidate_email} on {when}.",
        actor_id=user.id,
        actor_name=user.full_name,
        owner_id=user.id,
        student_email=interview.candidate_email,
        interview_id=interview.id,
    )
    return interview


@router.post("/{interview_id}/respond", response_model=Interview)
async def respond_to_invitation(
    interview_id: str, payload: RespondBody, user: UserDoc = Depends(require_role("student"))
) -> Interview:
    """A student accepts or declines an invitation addressed to their email."""
    doc = await db.interviews.find_one({"id": interview_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if doc["candidate_email"] != user.email:
        raise HTTPException(status_code=403, detail="This invitation was sent to another candidate.")
    if doc["candidate_status"] != "pending":
        raise HTTPException(status_code=409, detail="You have already responded to this invitation.")

    updated = await db.interviews.find_one_and_update(
        {"id": interview_id},
        {"$set": {"candidate_status": payload.response, "updated_at": utc_now()}},
        return_document=ReturnDocument.AFTER,
    )

    verb = "accepted" if payload.response == "accepted" else "declined"
    await record_activity(
        type=f"invitation_{verb}",
        message=f"{user.full_name} {verb} the invitation for '{doc['title']}'.",
        actor_id=user.id,
        actor_name=user.full_name,
        owner_id=doc["interviewer_id"],
        student_email=user.email,
        interview_id=interview_id,
    )
    return _serialise(updated)
