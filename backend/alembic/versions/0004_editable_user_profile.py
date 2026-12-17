"""extra feature: editable user profile (full name, major, year of study, bio)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("full_name", sa.String(60), nullable=True))
    op.add_column("users", sa.Column("major", sa.String(60), nullable=True))
    op.add_column("users", sa.Column("study_year", sa.SmallInteger(), nullable=True))
    op.add_column("users", sa.Column("bio", sa.String(300), nullable=True))
    op.create_check_constraint("ck_users_study_year_1_6", "users", "study_year BETWEEN 1 AND 6")


def downgrade() -> None:
    op.drop_constraint("ck_users_study_year_1_6", "users", type_="check")
    op.drop_column("users", "bio")
    op.drop_column("users", "study_year")
    op.drop_column("users", "major")
    op.drop_column("users", "full_name")
