"""Store encrypted Google connections and growth performance snapshots."""

import sqlalchemy as sa
from alembic import op

from app.core.db_types import JSON_DOCUMENT

revision = "0008_growth_analytics"
down_revision = "0007_workflows"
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
        "growth_connections",
        *base_columns(),
        sa.Column(
            "website_id",
            sa.Uuid(),
            sa.ForeignKey("websites.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("ga_property_id", sa.String()),
        sa.Column("search_property", sa.String()),
        sa.Column("encrypted_credentials", sa.String(), nullable=False),
    )
    op.create_index(
        "ix_growth_connections_workspace_id", "growth_connections", ["workspace_id"]
    )
    op.create_table(
        "growth_reports",
        *base_columns(),
        sa.Column(
            "website_id", sa.Uuid(), sa.ForeignKey("websites.id"), nullable=False
        ),
        sa.Column(
            "task_id", sa.Uuid(), sa.ForeignKey("tasks.id"), nullable=False, unique=True
        ),
        *[
            sa.Column(field, sa.String(), nullable=False)
            for field in (
                "period_start",
                "period_end",
                "previous_start",
                "previous_end",
            )
        ],
        sa.Column("metrics", JSON_DOCUMENT, nullable=False),
        sa.Column("findings", JSON_DOCUMENT, nullable=False),
    )
    for field in ("workspace_id", "website_id"):
        op.create_index(f"ix_growth_reports_{field}", "growth_reports", [field])
    with op.batch_alter_table(
        "workflow_runs",
        naming_convention={
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
        },
    ) as batch:
        batch.add_column(sa.Column("growth_task_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_workflow_runs_growth_task_id_tasks", "tasks", ["growth_task_id"], ["id"]
        )
    if op.get_bind().dialect.name == "sqlite":
        op.execute(
            "ALTER TABLE content_strategies ADD COLUMN growth_report_id CHAR(32) REFERENCES growth_reports(id)"
        )
    else:
        op.add_column(
            "content_strategies",
            sa.Column(
                "growth_report_id",
                sa.Uuid(),
                sa.ForeignKey("growth_reports.id"),
                nullable=True,
            ),
        )


def downgrade():
    op.drop_column("content_strategies", "growth_report_id")
    with op.batch_alter_table(
        "workflow_runs",
        naming_convention={
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
        },
    ) as batch:
        batch.drop_constraint(
            "fk_workflow_runs_growth_task_id_tasks", type_="foreignkey"
        )
        batch.drop_column("growth_task_id")
    op.drop_table("growth_reports")
    op.drop_table("growth_connections")
