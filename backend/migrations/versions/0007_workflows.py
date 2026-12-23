"""Persistent process manager schedules and execution history."""

import sqlalchemy as sa
from alembic import op

from app.core.db_types import JSON_DOCUMENT

revision = "0007_workflows"
down_revision = "0006_strategy_readiness"
branch_labels = None
depends_on = None


def base_columns():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    ]


def upgrade():
    op.create_table(
        "workflows",
        *base_columns(),
        sa.Column(
            "website_id", sa.Uuid(), sa.ForeignKey("websites.id"), nullable=False
        ),
        sa.Column("agent_id", sa.Uuid(), sa.ForeignKey("agents.id"), nullable=False),
        sa.Column("requester_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("idempotency_key", sa.String()),
        sa.UniqueConstraint("workspace_id", "requester_id", "idempotency_key"),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("configuration", JSON_DOCUMENT, nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "workflow_runs",
        *base_columns(),
        sa.Column(
            "workflow_id", sa.Uuid(), sa.ForeignKey("workflows.id"), nullable=False
        ),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("next_check_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("audit_task_id", sa.Uuid(), sa.ForeignKey("tasks.id")),
        sa.Column("strategy_task_id", sa.Uuid(), sa.ForeignKey("tasks.id")),
        sa.Column("strategy_id", sa.Uuid(), sa.ForeignKey("content_strategies.id")),
        sa.Column("content_task_ids", JSON_DOCUMENT, nullable=False),
        sa.Column("error", sa.String()),
        sa.UniqueConstraint("workflow_id", "scheduled_for"),
    )
    for table, fields in (
        ("workflows", ("workspace_id", "website_id", "next_run_at")),
        ("workflow_runs", ("workspace_id", "workflow_id", "state", "next_check_at")),
    ):
        for field in fields:
            op.create_index(f"ix_{table}_{field}", table, [field])


def downgrade():
    op.drop_table("workflow_runs")
    op.drop_table("workflows")
