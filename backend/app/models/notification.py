from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, false, func
from sqlalchemy.orm import Mapped, mapped_column

from app.constants import NOTIFICATION_KINDS
from app.database import Base

_kinds = ", ".join(f"'{k}'" for k in NOTIFICATION_KINDS)


class Notification(Base):
    """Extra feature: in-app notification for one user (bell icon in the header)."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    text: Mapped[str] = mapped_column(String(200), nullable=False)
    # Where the notification leads; SET NULL keeps the notification if the session/booking is deleted.
    session_id: Mapped[int | None] = mapped_column(ForeignKey("tutoring_sessions.id", ondelete="SET NULL"))
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id", ondelete="SET NULL"))
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(f"kind IN ({_kinds})", name="ck_notifications_kind"),
        Index("ix_notifications_user_unread", "user_id", "is_read"),
    )
