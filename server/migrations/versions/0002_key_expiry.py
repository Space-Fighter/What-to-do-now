"""Keys expire. A key that exists already gets one more year."""
import sqlalchemy as sa
from alembic import op

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None

IN_A_YEAR = sa.text("now() + interval '1 year'")


def upgrade():
    op.add_column('api_tokens', sa.Column('expires_at', sa.DateTime(timezone=True),
                                          server_default=IN_A_YEAR, nullable=False))


def downgrade():
    op.drop_column('api_tokens', 'expires_at')
