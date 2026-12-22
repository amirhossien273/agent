"""Track the local revision synchronized to WordPress."""

import sqlalchemy as sa
from alembic import op

revision = "0002_content_sync"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("contents", sa.Column("remote_version", sa.Integer(), nullable=True))
    op.add_column(
        "contents", sa.Column("remote_modified_gmt", sa.String(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("contents", "remote_modified_gmt")
    op.drop_column("contents", "remote_version")
