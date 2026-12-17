"""extra features: saved sessions (favorites) and a waitlist for fully booked sessions

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

OLD_KINDS = (
    "booking_created", "booking_cancelled", "session_changed", "session_deleted",
    "review_received", "review_reply", "message_received",
)
NEW_KINDS = OLD_KINDS + ("waitlist_promoted",)


def _kinds(kinds) -> str:
    return "kind IN (" + ", ".join(f"'{k}'" for k in kinds) + ")"


def upgrade() -> None:
    op.create_table(
        "favorites",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("tutoring_sessions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_favorites_session_id", "favorites", ["session_id"])
    op.create_table(
        "waitlist",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("tutoring_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("uq_waitlist_session_user", "waitlist", ["session_id", "user_id"], unique=True)
    op.drop_constraint("ck_notifications_kind", "notifications", type_="check")
    op.create_check_constraint("ck_notifications_kind", "notifications", _kinds(NEW_KINDS))


def downgrade() -> None:
    op.execute("DELETE FROM notifications WHERE kind = 'waitlist_promoted'")
    op.drop_constraint("ck_notifications_kind", "notifications", type_="check")
    op.create_check_constraint("ck_notifications_kind", "notifications", _kinds(OLD_KINDS))
    op.drop_index("uq_waitlist_session_user", table_name="waitlist")
    op.drop_table("waitlist")
    op.drop_index("ix_favorites_session_id", table_name="favorites")
    op.drop_table("favorites")
