"""Create Push Help requests and helper location fields."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_push_help"
down_revision = "0003_member_profiles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("current_latitude", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("current_longitude", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("location_updated_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "push_help_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("rider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("helper_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("issue_description", sa.String(500), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("location_label", sa.String(300), nullable=False),
        sa.Column("destination_label", sa.String(300), nullable=True),
        sa.Column("offered_fare_inr", sa.Integer(), nullable=False),
        sa.Column("matching_radius_m", sa.Integer(), nullable=False, server_default="1000"),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("cancellation_reason", sa.String(300), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("arrived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_push_help_requests_rider_id", "push_help_requests", ["rider_id"])
    op.create_index("ix_push_help_requests_helper_id", "push_help_requests", ["helper_id"])
    op.create_index("ix_push_help_requests_status", "push_help_requests", ["status"])


def downgrade() -> None:
    op.drop_table("push_help_requests")
    op.drop_column("users", "location_updated_at")
    op.drop_column("users", "current_longitude")
    op.drop_column("users", "current_latitude")
