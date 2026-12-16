from fastapi import APIRouter, Query, status

from app.deps import CurrentUser, DbSession
from app.schemas.booking import BookingReviewOut
from app.schemas.chat import ChatOut, ConversationOut, MessageIn, MessageOut, ReplyIn
from app.services import chat_service, review_service

router = APIRouter(prefix="/api", tags=["chat & reviews"])


@router.get("/chats", response_model=list[ConversationOut])
def conversations(user: CurrentUser, db: DbSession):
    """Extra feature: my conversations (one per booking, tutor ↔ student)."""
    return chat_service.conversations(db, user)


@router.get("/bookings/{booking_id}/messages", response_model=ChatOut)
def get_messages(
    booking_id: int,
    user: CurrentUser,
    db: DbSession,
    after_id: int = Query(default=0, ge=0, description="Only messages newer than this id (for polling)"),
):
    return chat_service.get_chat(db, user, booking_id, after_id)


@router.post("/bookings/{booking_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def send_message(booking_id: int, data: MessageIn, user: CurrentUser, db: DbSession):
    return chat_service.send(db, user, booking_id, data)


@router.post("/reviews/{review_id}/reply", response_model=BookingReviewOut)
def reply_to_review(review_id: int, data: ReplyIn, user: CurrentUser, db: DbSession):
    """Extra feature: the reviewed tutor answers a review once."""
    return review_service.reply_to_review(db, user, review_id, data)
