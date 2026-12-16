"""Extra feature: chat between the tutor and the student of a booking (simple polling, no WebSockets)."""
from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.constants import BOOKING_ACTIVE
from app.exceptions import BadRequest, Forbidden, NotFound
from app.models import Booking, Message, Notification, TutoringSession, User
from app.schemas.chat import ChatOut, ConversationOut, MessageIn, MessageOut
from app.schemas.common import UserOut
from app.services import notification_service


def _load(db: Session, booking_id: int) -> Booking:
    b = db.scalar(
        select(Booking)
        .where(Booking.id == booking_id)
        .options(joinedload(Booking.student), joinedload(Booking.session).joinedload(TutoringSession.tutor))
    )
    if b is None:
        raise NotFound("Conversation not found.")
    return b


def _check_participant(b: Booking, me: User) -> None:
    if me.id not in (b.student_id, b.session.tutor_id):
        raise Forbidden("Only the tutor and the student of this booking can see this chat.")


def _conversation(db: Session, b: Booking, me: User) -> ConversationOut:
    is_tutor = b.session.tutor_id == me.id
    last = db.scalar(select(Message).where(Message.booking_id == b.id).order_by(Message.id.desc()).limit(1))
    has_unread = db.scalar(
        select(func.count()).select_from(Notification).where(
            Notification.user_id == me.id,
            Notification.booking_id == b.id,
            Notification.kind == "message_received",
            Notification.is_read.is_(False),
        )
    )
    return ConversationOut(
        booking_id=b.id,
        session_id=b.session_id,
        session_title=b.session.title,
        session_subject=b.session.subject,
        starts_at=b.session.starts_at,
        other=UserOut.model_validate(b.student if is_tutor else b.session.tutor),
        my_role="tutor" if is_tutor else "student",
        status=b.status,
        last_message=last.body if last else None,
        last_at=last.created_at if last else None,
        has_unread=bool(has_unread),
    )


def conversations(db: Session, me: User) -> list[ConversationOut]:
    """My bookings as a student or tutor: all active ones, and cancelled ones that have messages."""
    has_messages = select(Message.id).where(Message.booking_id == Booking.id).exists()
    bookings = db.scalars(
        select(Booking)
        .join(Booking.session)
        .where(or_(Booking.student_id == me.id, TutoringSession.tutor_id == me.id))
        .where(or_(Booking.status == BOOKING_ACTIVE, has_messages))
        .options(joinedload(Booking.student), joinedload(Booking.session).joinedload(TutoringSession.tutor))
    ).unique().all()
    convs = [_conversation(db, b, me) for b in bookings]
    oldest = datetime.min.replace(tzinfo=timezone.utc)
    convs.sort(key=lambda c: (c.has_unread, c.last_at or oldest, c.starts_at), reverse=True)
    return convs


def get_chat(db: Session, me: User, booking_id: int, after_id: int = 0) -> ChatOut:
    b = _load(db, booking_id)
    _check_participant(b, me)
    msgs = db.scalars(
        select(Message)
        .where(Message.booking_id == booking_id, Message.id > after_id)
        .options(joinedload(Message.sender))
        .order_by(Message.id)
        .limit(200)
    ).all()
    notification_service.mark_chat_read(db, me, booking_id)  # opening the chat = reading it
    db.commit()
    return ChatOut(
        conversation=_conversation(db, b, me),
        messages=[
            MessageOut(id=m.id, body=m.body, created_at=m.created_at, sender=UserOut.model_validate(m.sender), is_mine=m.sender_id == me.id)
            for m in msgs
        ],
        can_send=b.status == BOOKING_ACTIVE,
    )


def send(db: Session, me: User, booking_id: int, data: MessageIn) -> MessageOut:
    b = _load(db, booking_id)
    _check_participant(b, me)
    if b.status != BOOKING_ACTIVE:
        raise BadRequest("This booking was cancelled; the chat is read-only.")
    msg = Message(booking_id=b.id, sender_id=me.id, body=data.body)
    db.add(msg)

    recipient = b.session.tutor_id if me.id == b.student_id else b.student_id
    text = f"New message from {me.username} about “{b.session.title}”"
    # One unread notification per chat: update it instead of creating a new one for every message.
    existing = db.scalar(
        select(Notification).where(
            Notification.user_id == recipient,
            Notification.booking_id == b.id,
            Notification.kind == "message_received",
            Notification.is_read.is_(False),
        )
    )
    if existing:
        existing.text = text
        existing.created_at = datetime.now(timezone.utc)
    else:
        notification_service.notify(db, recipient, "message_received", text, b.session_id, b.id)
    db.commit()
    db.refresh(msg)  # load created_at set by the database
    return MessageOut(id=msg.id, body=msg.body, created_at=msg.created_at, sender=UserOut.model_validate(me), is_mine=True)
