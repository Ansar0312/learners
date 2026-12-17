from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import BOOKING_ACTIVE
from app.database import Base


class Booking(Base):
    """A student's place in a session. Cancelled rows are kept as history."""

    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("tutoring_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(10), nullable=False, default=BOOKING_ACTIVE)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    session: Mapped["TutoringSession"] = relationship(back_populates="bookings")
    student: Mapped["User"] = relationship(back_populates="bookings")
    review: Mapped["Review | None"] = relationship(
        back_populates="booking", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )

    __table_args__ = (
        CheckConstraint("status IN ('active', 'cancelled')", name="ck_bookings_status"),
        # Capacity rule in the database itself: at most ONE active booking per session,
        # so two simultaneous requests can never both get the place.
        Index(
            "uq_bookings_one_active_per_session",
            "session_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )
