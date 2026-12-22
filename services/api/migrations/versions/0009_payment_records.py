"""Add manual UPI payment confirmation and dispute records."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009_payment_records"
down_revision = "0008_admin_operations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "payment_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("service_type", sa.String(20), nullable=False),
        sa.Column("request_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("payer_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payee_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount_inr", sa.Integer(), nullable=False),
        sa.Column("upi_reference", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="awaiting_confirmation"),
        sa.Column("dispute_reason", sa.Text(), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("resolved_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("payer_submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("payee_confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("service_type", "request_id", name="uq_payment_service_request"),
    )
    op.create_index("ix_payment_records_request_id", "payment_records", ["request_id"])
    op.create_index("ix_payment_records_payer_user_id", "payment_records", ["payer_user_id"])
    op.create_index("ix_payment_records_payee_user_id", "payment_records", ["payee_user_id"])
    op.create_index("ix_payment_records_status_created", "payment_records", ["status", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_payment_records_status_created", table_name="payment_records")
    op.drop_index("ix_payment_records_payee_user_id", table_name="payment_records")
    op.drop_index("ix_payment_records_payer_user_id", table_name="payment_records")
    op.drop_index("ix_payment_records_request_id", table_name="payment_records")
    op.drop_table("payment_records")
