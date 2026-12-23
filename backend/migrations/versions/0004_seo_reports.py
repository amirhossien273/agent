"""Store site-specific SEO criteria and independent audit reports."""

import sqlalchemy as sa
from alembic import op

from app.core.db_types import JSON_DOCUMENT

revision = "0004_seo_reports"
down_revision = "0003_agent_kind"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "websites",
        sa.Column("seo_criteria", JSON_DOCUMENT, nullable=False, server_default="[]"),
    )
    op.create_table(
        "seo_audit_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column(
            "website_id", sa.Uuid(), sa.ForeignKey("websites.id"), nullable=False
        ),
        sa.Column("task_id", sa.Uuid(), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("collection", sa.String(), nullable=False),
        sa.Column("remote_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("keyword", sa.String(), nullable=False),
        sa.Column("modified_gmt", sa.String(), nullable=True),
        sa.Column("findings", JSON_DOCUMENT, nullable=False),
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
        sa.UniqueConstraint("task_id", "collection", "remote_id"),
    )
    for field in ("workspace_id", "website_id", "task_id"):
        op.create_index(f"ix_seo_audit_reports_{field}", "seo_audit_reports", [field])


def downgrade() -> None:
    op.drop_table("seo_audit_reports")
    op.drop_column("websites", "seo_criteria")
