from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.common import UserOut


class BookingSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    subject: str
    starts_at: datetime
    place: str
    tutor: UserOut
    is_online: bool
    meeting_url: str | None  # the student of this booking is a participant, so the link is shown


class BookingReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rating: int
    comment: str | None
    tutor_reply: str | None = None


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: Literal["active", "cancelled"]
    created_at: datetime
    cancelled_at: datetime | None
    student: UserOut
    session: BookingSessionOut
    review: BookingReviewOut | None = None
