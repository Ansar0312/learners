from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class WaitlistEntry(Base):
    """Extra feature: a student waiting for a fully booked session.
    When the booking is cancelled, the first entry (smallest id) automatically gets the place."""

    __tablename__ = "waitlist"

    id: Mapped[int] = mapped_column(primary_key=True)  # order in the queue
    session_id: Mapped[int] = mapped_column(
        ForeignKey("tutoring_sessions.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship()

    __table_args__ = (
        # one place in the queue per student and session; also makes "next in queue" fast
        Index("uq_waitlist_session_user", "session_id", "user_id", unique=True),
    )
