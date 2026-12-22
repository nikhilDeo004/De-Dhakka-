"""Enable PostGIS extension for geospatial features.

Revision ID: 0001_enable_postgis
Revises:
"""
from alembic import op

revision = "0001_enable_postgis"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")


def downgrade() -> None:
    # Keep the extension: other database objects may depend on it.
    pass
