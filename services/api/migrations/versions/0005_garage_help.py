"""Add garage service locations and Garage Help request workflow."""
from alembic import op
import sqlalchemy as sa

revision = "0005_garage_help"
down_revision = "0004_push_help"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("garage_profiles", sa.Column("latitude", sa.Float(), nullable=True))
    op.add_column("garage_profiles", sa.Column("longitude", sa.Float(), nullable=True))
    op.add_column("garage_profiles", sa.Column("service_radius_m", sa.Integer(), nullable=False, server_default="5000"))
    op.create_table(
        "garage_help_requests",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("rider_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("garage_id", sa.UUID(), sa.ForeignKey("garage_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("issue_description", sa.String(500), nullable=False),
        sa.Column("service_requested", sa.String(60), nullable=False),
        sa.Column("vehicle_type", sa.String(30), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("location_label", sa.String(300), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="requested"),
        sa.Column("quote_amount_inr", sa.Integer(), nullable=True),
        sa.Column("quote_note", sa.String(500), nullable=True),
        sa.Column("cancellation_reason", sa.String(300), nullable=True),
        sa.Column("quoted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_garage_help_requests_rider_id", "garage_help_requests", ["rider_id"])
    op.create_index("ix_garage_help_requests_garage_id", "garage_help_requests", ["garage_id"])
    op.create_index("ix_garage_help_requests_status", "garage_help_requests", ["status"])


def downgrade() -> None:
    op.drop_table("garage_help_requests")
    op.drop_column("garage_profiles", "service_radius_m")
    op.drop_column("garage_profiles", "longitude")
    op.drop_column("garage_profiles", "latitude")
