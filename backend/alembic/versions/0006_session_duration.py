"""extra feature: session length (15-240 minutes), used for time-conflict checks

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tutoring_sessions", sa.Column("duration_minutes", sa.SmallInteger(), nullable=False, server_default=sa.text("60")))
    op.create_check_constraint("ck_sessions_duration_15_240", "tutoring_sessions", "duration_minutes BETWEEN 15 AND 240")


def downgrade() -> None:
    op.drop_constraint("ck_sessions_duration_15_240", "tutoring_sessions", type_="check")
    op.drop_column("tutoring_sessions", "duration_minutes")
