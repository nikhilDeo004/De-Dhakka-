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


def downgrade() -> None:
    op.drop_constraint("fk_safety_incidents_reviewed_by_users", "safety_incidents", type_="foreignkey")
    op.drop_column("safety_incidents", "reviewed_at")
    op.drop_column("safety_incidents", "reviewed_by")
    op.drop_column("safety_incidents", "review_note")
