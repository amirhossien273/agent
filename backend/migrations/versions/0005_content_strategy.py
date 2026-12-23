"""Persist content strategies and independently approved planning items."""

import sqlalchemy as sa
from alembic import op

from app.core.db_types import JSON_DOCUMENT

revision = "0005_content_strategy"
down_revision = "0004_seo_reports"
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
        "content_strategies",
        *base_columns(),
        sa.Column(
            "website_id", sa.Uuid(), sa.ForeignKey("websites.id"), nullable=False
        ),
        sa.Column(
            "task_id", sa.Uuid(), sa.ForeignKey("tasks.id"), nullable=False, unique=True
        ),
        sa.Column(
            "audit_task_id", sa.Uuid(), sa.ForeignKey("tasks.id"), nullable=False
        ),
        sa.Column("goal", sa.String(), nullable=False),
        sa.Column("audience", sa.String(), nullable=False),
        sa.Column("timeframe_days", sa.Integer(), nullable=False),
        sa.Column("summary", sa.String(), nullable=False),
        sa.Column("source_report_ids", JSON_DOCUMENT, nullable=False),
    )
    op.create_table(
        "content_strategy_items",
        *base_columns(),
        sa.Column(
            "strategy_id",
            sa.Uuid(),
            sa.ForeignKey("content_strategies.id"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        *[
            sa.Column(field, sa.String(), nullable=False)
            for field in (
                "title",
                "keyword",
                "objective",
                "rationale",
                "brief",
                "priority",
            )
        ],
        sa.Column("source_report_ids", JSON_DOCUMENT, nullable=False),
        sa.Column(
            "task_id", sa.Uuid(), sa.ForeignKey("tasks.id"), nullable=True, unique=True
        ),
        sa.Column("approved_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=True),
        sa.UniqueConstraint("strategy_id", "position"),
    )
    for table, fields in (
        ("content_strategies", ("workspace_id", "website_id")),
        ("content_strategy_items", ("workspace_id", "strategy_id")),
    ):
        for field in fields:
            op.create_index(f"ix_{table}_{field}", table, [field])


def downgrade():
    op.drop_table("content_strategy_items")
    op.drop_table("content_strategies")
