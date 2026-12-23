"""Allow automatic site assessment and plans without SEO audits."""

import sqlalchemy as sa
from alembic import op

from app.core.db_types import JSON_DOCUMENT

revision = "0006_strategy_readiness"
down_revision = "0005_content_strategy"
branch_labels = None
depends_on = None


def upgrade():
    sqlite = op.get_bind().dialect.name == "sqlite"
    if sqlite:
        op.execute(
            "CREATE TEMP TABLE strategy_items_backup AS SELECT * FROM content_strategy_items"
        )
        op.drop_table("content_strategy_items")
    with op.batch_alter_table("content_strategies") as batch:
        batch.alter_column("audit_task_id", existing_type=sa.Uuid(), nullable=True)
    if sqlite:
        op.create_table(
            "content_strategy_items",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column(
                "workspace_id",
                sa.Uuid(),
                sa.ForeignKey("workspaces.id"),
                nullable=False,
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
                "task_id",
                sa.Uuid(),
                sa.ForeignKey("tasks.id"),
                nullable=True,
                unique=True,
            ),
            sa.Column(
                "approved_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=True
            ),
            sa.UniqueConstraint("strategy_id", "position"),
        )
        for field in ("workspace_id", "strategy_id"):
            op.create_index(
                f"ix_content_strategy_items_{field}", "content_strategy_items", [field]
            )
        fields = "id, workspace_id, created_at, updated_at, strategy_id, position, title, keyword, objective, rationale, brief, priority, source_report_ids, task_id, approved_by"
        op.execute(
            f"INSERT INTO content_strategy_items ({fields}) SELECT {fields} FROM strategy_items_backup"
        )
        op.execute("DROP TABLE strategy_items_backup")
    op.add_column(
        "content_strategy_items",
        sa.Column(
            "content_type", sa.String(), nullable=False, server_default="article"
        ),
    )
    op.add_column(
        "content_strategy_items",
        sa.Column("target_collection", sa.String(), nullable=True),
    )
    op.add_column(
        "content_strategy_items",
        sa.Column("target_remote_id", sa.Integer(), nullable=True),
    )
    op.create_table(
        "site_readiness_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column(
            "website_id", sa.Uuid(), sa.ForeignKey("websites.id"), nullable=False
        ),
        sa.Column(
            "strategy_id",
            sa.Uuid(),
            sa.ForeignKey("content_strategies.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "task_id", sa.Uuid(), sa.ForeignKey("tasks.id"), nullable=False, unique=True
        ),
        sa.Column("stage", sa.String(), nullable=False),
        sa.Column("assessment", JSON_DOCUMENT, nullable=False),
        sa.Column("inventory", JSON_DOCUMENT, nullable=False),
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
    )
    for field in ("workspace_id", "website_id"):
        op.create_index(
            f"ix_site_readiness_reports_{field}", "site_readiness_reports", [field]
        )


def downgrade():
    connection = op.get_bind()
    if connection.scalar(
        sa.text("SELECT COUNT(*) FROM content_strategies WHERE audit_task_id IS NULL")
    ):
        raise RuntimeError(
            "Cannot downgrade while strategies without audit reports exist."
        )
    if connection.dialect.name == "sqlite" and connection.scalar(
        sa.text("SELECT COUNT(*) FROM content_strategy_items")
    ):
        raise RuntimeError(
            "Cannot downgrade populated SQLite strategy tables without a backup and explicit migration."
        )
    op.drop_table("site_readiness_reports")
    for field in ("target_remote_id", "target_collection", "content_type"):
        op.drop_column("content_strategy_items", field)
    with op.batch_alter_table("content_strategies") as batch:
        batch.alter_column("audit_task_id", existing_type=sa.Uuid(), nullable=False)
