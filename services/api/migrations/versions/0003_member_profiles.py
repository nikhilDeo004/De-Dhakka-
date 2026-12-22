"""Add helper settings and garage onboarding."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_member_profiles"
down_revision = "0002_authentication"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("helper_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("users", sa.Column("licence_number", sa.String(80), nullable=True))
    op.add_column("users", sa.Column("vehicle_type", sa.String(30), nullable=True))
    op.add_column("users", sa.Column("vehicle_number", sa.String(20), nullable=True))
    op.add_column("users", sa.Column("helper_radius_m", sa.Integer(), nullable=False, server_default="1000"))
    op.add_column("users", sa.Column("helper_method", sa.String(30), nullable=False, server_default="hand_push"))
    op.create_table(
        "garage_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("business_name", sa.String(160), nullable=False),
        sa.Column("contact_phone", sa.String(20), nullable=False),
        sa.Column("address", sa.String(500), nullable=False),
        sa.Column("pincode", sa.String(10), nullable=False),
        sa.Column("services", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("vehicle_types", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("verification_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("admin_note", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_garage_profiles_owner_user_id", "garage_profiles", ["owner_user_id"], unique=True)


def downgrade() -> None:
    op.drop_table("garage_profiles")
    op.drop_column("users", "helper_method")
    op.drop_column("users", "helper_radius_m")
    op.drop_column("users", "vehicle_number")
    op.drop_column("users", "vehicle_type")
    op.drop_column("users", "licence_number")
    op.drop_column("users", "helper_enabled")
