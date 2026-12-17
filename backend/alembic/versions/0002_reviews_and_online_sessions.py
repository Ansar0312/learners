"""extra features: reviews table, online sessions with a video-call link

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tutoring_sessions",
        sa.Column("is_online", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("tutoring_sessions", sa.Column("meeting_url", sa.String(200), nullable=True))
    op.create_check_constraint(
        "ck_sessions_online_has_link", "tutoring_sessions", "is_online = (meeting_url IS NOT NULL)"
    )

    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "booking_id", sa.Integer(), sa.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, unique=True
        ),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tutor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_reviews_rating_1_5"),
        sa.CheckConstraint("author_id <> tutor_id", name="ck_reviews_not_self"),
    )
    op.create_index("ix_reviews_author_id", "reviews", ["author_id"])
    op.create_index("ix_reviews_tutor_id", "reviews", ["tutor_id"])


def downgrade() -> None:
    op.drop_table("reviews")
    op.drop_constraint("ck_sessions_online_has_link", "tutoring_sessions", type_="check")
    op.drop_column("tutoring_sessions", "meeting_url")
    op.drop_column("tutoring_sessions", "is_online")
