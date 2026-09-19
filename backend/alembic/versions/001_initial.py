"""initial tables

Revision ID: 001
Revises:
Create Date: 2026-09-19
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "graph_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("changelog", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_table(
        "episodes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("scenario_id", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), server_default="running"),
        sa.Column("adjudicator", sa.String(16), server_default="jev"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_table(
        "world_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("episode_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("episodes.id"), nullable=False),
        sa.Column("tick", sa.Integer(), server_default="0"),
        sa.Column("state", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_table(
        "decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("episode_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("episodes.id"), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("conflict_type", sa.String(64), nullable=True),
        sa.Column("policy_result", sa.String(32), nullable=False),
        sa.Column("zone", sa.String(64), nullable=True),
        sa.Column("jev_called", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("jev_confidence", sa.Float(), nullable=True),
        sa.Column("explanation", sa.Text(), server_default=""),
        sa.Column("citation", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("evidence", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("payload", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_table(
        "alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("episode_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("episodes.id"), nullable=False),
        sa.Column("decision_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("decisions.id"), nullable=False),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("zone", sa.String(64), nullable=False),
        sa.Column("severity", sa.String(16), server_default="medium"),
        sa.Column("explanation", sa.Text(), server_default=""),
        sa.Column("evidence", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("review", sa.String(16), server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_table(
        "traces",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("episode_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("episodes.id"), nullable=False),
        sa.Column("node", sa.String(64), nullable=False),
        sa.Column("latency_ms", sa.Float(), server_default="0"),
        sa.Column("jev_called", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("input", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("output", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("traces")
    op.drop_table("alerts")
    op.drop_table("decisions")
    op.drop_table("world_states")
    op.drop_table("episodes")
    op.drop_table("graph_versions")
