"""Extra feature: in-app notifications. Other services call notify() inside their own transaction."""
from sqlalchemy import distinct, func, select, update
from sqlalchemy.orm import Session

from app.exceptions import NotFound
from app.models import Notification, User
from app.schemas.notification import NotificationList, NotificationOut, UnreadCounts


def notify(
    db: Session,
    user_id: int,
    kind: str,
    text: str,
    session_id: int | None = None,
    booking_id: int | None = None,
) -> None:
    """Add a notification; it is saved by the caller's commit together with the action itself."""
    db.add(Notification(user_id=user_id, kind=kind, text=text[:200], session_id=session_id, booking_id=booking_id))


def list_for(db: Session, me: User, limit: int = 30) -> NotificationList:
    items = db.scalars(
        select(Notification)
        .where(Notification.user_id == me.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
    ).all()
    return NotificationList(unread=unread_counts(db, me).unread, items=[NotificationOut.model_validate(n) for n in items])


def unread_counts(db: Session, me: User) -> UnreadCounts:
    base = (Notification.user_id == me.id) & Notification.is_read.is_(False)
    unread = db.scalar(select(func.count()).select_from(Notification).where(base))
    chats = db.scalar(
        select(func.count(distinct(Notification.booking_id))).where(base, Notification.kind == "message_received")
    )
    return UnreadCounts(unread=unread or 0, messages=chats or 0)


def mark_read(db: Session, me: User, notification_id: int) -> NotificationOut:
    n = db.get(Notification, notification_id)
    if n is None or n.user_id != me.id:  # someone else's notification looks the same as a missing one
        raise NotFound("Notification not found.")
    n.is_read = True
    db.commit()
    return NotificationOut.model_validate(n)


def mark_all_read(db: Session, me: User) -> UnreadCounts:
    db.execute(update(Notification).where(Notification.user_id == me.id).values(is_read=True))
    db.commit()
    return UnreadCounts(unread=0, messages=0)


def mark_chat_read(db: Session, me: User, booking_id: int) -> None:
    db.execute(
        update(Notification)
        .where(
            Notification.user_id == me.id,
            Notification.booking_id == booking_id,
            Notification.kind == "message_received",
            Notification.is_read.is_(False),
        )
        .values(is_read=True)
    )
