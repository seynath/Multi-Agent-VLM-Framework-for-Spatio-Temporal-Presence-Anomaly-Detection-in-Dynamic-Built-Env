"""add decisions.rubric jsonb

Revision ID: 002
Revises: 001
Create Date: 2026-09-20
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, Sequence[str], None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("decisions", sa.Column("rubric", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("decisions", "rubric")
