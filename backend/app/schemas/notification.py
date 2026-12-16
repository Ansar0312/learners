from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    text: str
    session_id: int | None
    booking_id: int | None
    is_read: bool
    created_at: datetime


class NotificationList(BaseModel):
    unread: int
    items: list[NotificationOut]


class UnreadCounts(BaseModel):
    unread: int  # all unread notifications (bell badge)
    messages: int  # conversations with new messages (Messages tab badge)
