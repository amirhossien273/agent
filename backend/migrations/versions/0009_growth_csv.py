"""Persist validated CSV analytics imports for offline growth reports."""

import sqlalchemy as sa
from alembic import op

from app.core.db_types import JSON_DOCUMENT

revision = "0009_growth_csv"
down_revision = "0008_growth_analytics"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "growth_imports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column(
            "website_id", sa.Uuid(), sa.ForeignKey("websites.id"), nullable=False
        ),
        sa.Column("requester_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        *[
            sa.Column(field, sa.String(), nullable=False)
            for field in (
                "digest",
                "source",
                "period_start",
                "period_end",
                "previous_start",
                "previous_end",
            )
        ],
        sa.Column("metrics", JSON_DOCUMENT, nullable=False),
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
        sa.UniqueConstraint("website_id", "digest"),
    )
    for field in ("workspace_id", "website_id"):
        op.create_index(f"ix_growth_imports_{field}", "growth_imports", [field])
    if op.get_bind().dialect.name == "sqlite":
        op.execute(
            "ALTER TABLE growth_reports ADD COLUMN import_id CHAR(32) REFERENCES growth_imports(id)"
        )
    else:
        op.add_column(
            "growth_reports",
            sa.Column(
                "import_id",
                sa.Uuid(),
                sa.ForeignKey("growth_imports.id"),
                nullable=True,
            ),
        )


def downgrade():
    op.drop_column("growth_reports", "import_id")
    op.drop_table("growth_imports")
