"""Distinguish read-only SEO agents from content agents."""

import sqlalchemy as sa
from alembic import op

revision = "0003_agent_kind"
down_revision = "0002_content_sync"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "agents",
        sa.Column("kind", sa.String(), nullable=False, server_default="content"),
    )


def downgrade() -> None:
    op.drop_column("agents", "kind")
