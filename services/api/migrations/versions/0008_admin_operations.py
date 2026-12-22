"""Add admin incident review metadata."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008_admin_operations"
down_revision = "0007_safety"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("safety_incidents", sa.Column("review_note", sa.String(1000), nullable=True))
    op.add_column("safety_incidents", sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("safety_incidents", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key("fk_safety_incidents_reviewed_by_users", "safety_incidents", "users", ["reviewed_by"], ["id"], ondelete="SET NULL")
    op.create_table(
        "admin_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("admin_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("action_type", sa.String(60), nullable=False),
        sa.Column("target_type", sa.String(40), nullable=False),
        sa.Column("target_id", sa.String(80), nullable=False),
        sa.Column("reason", sa.String(1000), nullable=False),
        sa.Column("details", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_admin_actions_admin_user_id", "admin_actions", ["admin_user_id"])


def downgrade() -> None:
    op.drop_index("ix_admin_actions_admin_user_id", table_name="admin_actions")
    op.drop_table("admin_actions")
    op.drop_constraint("fk_safety_incidents_reviewed_by_users", "safety_incidents", type_="foreignkey")
    op.drop_column("safety_incidents", "reviewed_at")
    op.drop_column("safety_incidents", "reviewed_by")
    op.drop_column("safety_incidents", "review_note")
