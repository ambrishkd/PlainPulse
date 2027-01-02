"""widen web_vitals rating column to varchar 32

Revision ID: 42dacf2a4d7f
Revises: f60adfd21af3
Create Date: 2027-01-02 21:25:46.177330
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '42dacf2a4d7f'
down_revision: str | Sequence[str] | None = 'f60adfd21af3'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "web_vitals",
        "rating",
        existing_type=sa.String(length=16),
        type_=sa.String(length=32),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "web_vitals",
        "rating",
        existing_type=sa.String(length=32),
        type_=sa.String(length=16),
        existing_nullable=False,
    )
