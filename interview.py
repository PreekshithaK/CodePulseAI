"""Interview models for Phase 1: schedule metadata only — no rooms, editors or AI yet."""

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, EmailStr, Field

Difficulty = Literal["easy", "medium", "hard"]
Language = Literal["python", "javascript", "java", "cpp", "sql"]
CandidateStatus = Literal["pending", "accepted", "declined"]
Phase = Literal["upcoming", "completed"]


class InterviewCreate(BaseModel):
    """Body of POST /api/interviews."""

    title: str = Field(min_length=3, max_length=120)
    candidate_email: EmailStr
    scheduled_at: datetime
    duration_minutes: int = Field(default=45, ge=15, le=240)
    difficulty: Difficulty = "medium"
    language: Language = "python"
    notes: str | None = Field(default=None, max_length=500)


class Interview(BaseModel):
    """interviews collection document AND the public response (mirrors the TS `Interview`).

    `phase` is derived on read (server-clock comparison), never stored.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    candidate_email: str
    scheduled_at: datetime
    duration_minutes: int
    difficulty: Difficulty
    language: Language
    notes: str | None = None
    status: Literal["scheduled"] = "scheduled"
    candidate_status: CandidateStatus = "pending"
    interviewer_id: str
    interviewer_name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    phase: Phase = "upcoming"


class InterviewStats(BaseModel):
    """Server-computed counts for the interviewer dashboard (mirrors TS `InterviewStats`)."""

    total_interviews: int
    upcoming_interviews: int
    completed_interviews: int
    total_candidates: int


class RespondBody(BaseModel):
    """Body of POST /api/interviews/{id}/respond (a student answering an invitation)."""

    response: Literal["accepted", "declined"]
