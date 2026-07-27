"""Initial QA-Tracker schema."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

priority = sa.Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="priority")
executionstatus = sa.Enum("PASS", "FAIL", "BLOCKED", "NOT_RUN", name="executionstatus")
defectseverity = sa.Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="defectseverity")
defectstatus = sa.Enum("OPEN", "IN_PROGRESS", "RETEST", "CLOSED", name="defectstatus")

def upgrade():
    op.create_table("test_cases", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(255), nullable=False),
        sa.Column("steps", sa.Text(), nullable=False), sa.Column("expected_result", sa.Text(), nullable=False),
        sa.Column("priority", priority, nullable=False), sa.Column("tags", sa.String(500), nullable=False, server_default=""),
        sa.Column("linked_requirement", sa.String(255)), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_test_cases_title", "test_cases", ["title"])
    op.create_table("test_runs", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(255), nullable=False),
        sa.Column("sprint_name", sa.String(120), nullable=False), sa.Column("sprint_start", sa.Date(), nullable=False),
        sa.Column("sprint_end", sa.Date(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_table("executions", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("test_run_id", sa.Integer(), sa.ForeignKey("test_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("test_case_id", sa.Integer(), sa.ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", executionstatus, nullable=False), sa.Column("comment", sa.Text(), nullable=False, server_default=""),
        sa.Column("executed_at", sa.DateTime(timezone=True)), sa.UniqueConstraint("test_run_id", "test_case_id", name="uq_run_case"))
    op.create_table("defects", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""), sa.Column("severity", defectseverity, nullable=False),
        sa.Column("status", defectstatus, nullable=False), sa.Column("source", sa.String(120), nullable=False, server_default="Manual"),
        sa.Column("test_case_id", sa.Integer(), sa.ForeignKey("test_cases.id", ondelete="SET NULL")),
        sa.Column("execution_id", sa.Integer(), sa.ForeignKey("executions.id", ondelete="SET NULL"), unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    for table, columns in [("test_runs", ["name", "sprint_name"]), ("executions", ["test_run_id", "test_case_id"]),
                           ("defects", ["title", "severity", "status", "test_case_id"])]:
        for column in columns: op.create_index(f"ix_{table}_{column}", table, [column])

def downgrade():
    op.drop_table("defects"); op.drop_table("executions"); op.drop_table("test_runs"); op.drop_table("test_cases")
    defectstatus.drop(op.get_bind()); defectseverity.drop(op.get_bind()); executionstatus.drop(op.get_bind()); priority.drop(op.get_bind())

