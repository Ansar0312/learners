from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.schemas.common import UserOut


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5, description="1–5 stars")
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None

    @field_validator("comment")
    @classmethod
    def _empty_to_none(cls, v: str | None) -> str | None:
        return v or None


class ReviewOut(BaseModel):
    id: int
    rating: int
    comment: str | None
    created_at: datetime
    author: UserOut
    session_title: str
    session_subject: str
    tutor_reply: str | None = None
    replied_at: datetime | None = None


class ProfileOut(BaseModel):
    """Extra feature: tutor profile and data for the printable certificate."""

    user: UserOut
    member_since: datetime
    sessions_taught: int  # sessions that already took place with a student
    upcoming_sessions: int
    students_helped: int  # distinct students
    sessions_attended: int  # as a student
    average_rating: float | None
    reviews_count: int
    rating_breakdown: dict[str, int]  # {"5": 3, "4": 1, ...}
    subjects: list[str]
    reviews: list[ReviewOut]
    certificate_eligible: bool
