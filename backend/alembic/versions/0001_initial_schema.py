"""initial schema: users, tutoring_sessions, bookings

Revision ID: 0001
Revises:
Create Date: 2026-12-16
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SUBJECTS = ("Calculus", "Programming", "Statistics", "Physics", "English", "Chemistry")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(20), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("uq_users_username_lower", "users", [sa.text("lower(username)")], unique=True)

    op.create_table(
        "tutoring_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tutor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("subject", sa.String(30), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("place", sa.String(60), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "subject IN (" + ", ".join(f"'{s}'" for s in SUBJECTS) + ")", name="ck_sessions_subject"
        ),
        sa.CheckConstraint("length(trim(title)) > 0", name="ck_sessions_title_not_blank"),
        sa.CheckConstraint("length(trim(place)) > 0", name="ck_sessions_place_not_blank"),
    )
    op.create_index("ix_tutoring_sessions_tutor_id", "tutoring_sessions", ["tutor_id"])
    op.create_index("ix_tutoring_sessions_subject", "tutoring_sessions", ["subject"])
    op.create_index("ix_tutoring_sessions_starts_at", "tutoring_sessions", ["starts_at"])

    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "session_id", sa.Integer(), sa.ForeignKey("tutoring_sessions.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'cancelled')", name="ck_bookings_status"),
    )
    op.create_index("ix_bookings_session_id", "bookings", ["session_id"])
    op.create_index("ix_bookings_student_id", "bookings", ["student_id"])
    op.create_index(
        "uq_bookings_one_active_per_session",
        "bookings",
        ["session_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )


def downgrade() -> None:
    op.drop_table("bookings")
    op.drop_table("tutoring_sessions")
    op.drop_index("uq_users_username_lower", table_name="users")
    op.drop_table("users")
