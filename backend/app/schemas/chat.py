from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from app.schemas.common import UserOut


class MessageIn(BaseModel):
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class MessageOut(BaseModel):
    id: int
    body: str
    created_at: datetime
    sender: UserOut
    is_mine: bool


class ConversationOut(BaseModel):
    booking_id: int
    session_id: int
    session_title: str
    session_subject: str
    starts_at: datetime
    other: UserOut
    my_role: Literal["tutor", "student"]
    status: Literal["active", "cancelled"]
    last_message: str | None
    last_at: datetime | None
    has_unread: bool


class ChatOut(BaseModel):
    conversation: ConversationOut
    messages: list[MessageOut]
    can_send: bool  # cancelled bookings are read-only


class ReplyIn(BaseModel):
    reply: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
