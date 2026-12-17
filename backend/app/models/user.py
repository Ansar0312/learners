from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, SmallInteger, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # Extra feature: editable public profile (all optional).
    full_name: Mapped[str | None] = mapped_column(String(60))
    major: Mapped[str | None] = mapped_column(String(60))
    study_year: Mapped[int | None] = mapped_column(SmallInteger)  # 1–4 bachelor, 5–6 master
    bio: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    sessions: Mapped[list["TutoringSession"]] = relationship(
        back_populates="tutor", cascade="all, delete-orphan", passive_deletes=True
    )
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="student", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        # Usernames are unique regardless of letter case ("Dias" == "dias").
        Index("uq_users_username_lower", func.lower(username), unique=True),
        CheckConstraint("study_year BETWEEN 1 AND 6", name="ck_users_study_year_1_6"),
    )
