"""Persist the standalone readiness report and initial diagnostic task links."""

import sqlalchemy as sa
from alembic import op

revision = "0010_initial_diagnostics"
down_revision = "0009_growth_csv"
branch_labels = None
depends_on = None

NAMING = {"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"}


def upgrade():
    with op.batch_alter_table(
        "site_readiness_reports", naming_convention=NAMING
    ) as batch:
        batch.alter_column("strategy_id", existing_type=sa.Uuid(), nullable=True)
    with op.batch_alter_table("workflow_runs", naming_convention=NAMING) as batch:
        for field in ("readiness_task_id", "posts_audit_task_id"):
            batch.add_column(sa.Column(field, sa.Uuid(), nullable=True))
            batch.create_foreign_key(
                f"fk_workflow_runs_{field}_tasks", "tasks", [field], ["id"]
            )


def downgrade():
    with op.batch_alter_table("workflow_runs", naming_convention=NAMING) as batch:
        for field in ("posts_audit_task_id", "readiness_task_id"):
            batch.drop_constraint(f"fk_workflow_runs_{field}_tasks", type_="foreignkey")
            batch.drop_column(field)
    # Standalone diagnostics have no strategy to associate with the old schema.
    op.execute("DELETE FROM site_readiness_reports WHERE strategy_id IS NULL")
    with op.batch_alter_table(
        "site_readiness_reports", naming_convention=NAMING
    ) as batch:
        batch.alter_column("strategy_id", existing_type=sa.Uuid(), nullable=False)
