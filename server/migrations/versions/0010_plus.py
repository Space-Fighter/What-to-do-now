"""Who pays. Everybody starts without."""
import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"


def upgrade():
    op.add_column("users", sa.Column("plus", sa.Boolean(), nullable=False, server_default="false"))


def downgrade():
    op.drop_column("users", "plus")
