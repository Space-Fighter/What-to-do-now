"""An answer can ask with cards, and show a plan before it is saved."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0008"
down_revision = "0007"


def upgrade():
    for name in ("questions", "plan"):
        op.add_column("messages", sa.Column(name, JSONB(), server_default="[]", nullable=False))


def downgrade():
    for name in ("plan", "questions"):
        op.drop_column("messages", name)
