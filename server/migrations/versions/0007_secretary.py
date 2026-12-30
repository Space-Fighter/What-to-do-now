"""A skipped task can be opened again, and an answer can offer choices."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0007"
down_revision = "0006"


def upgrade():
    op.drop_constraint("action_is_known", "progress_log")
    op.create_check_constraint("action_is_known", "progress_log", "action in ('done', 'snooze', 'skip', 'reopen')")
    op.add_column("messages", sa.Column("about", sa.Uuid(), nullable=True))
    op.add_column("messages", sa.Column("choices", JSONB(), server_default="[]", nullable=False))


def downgrade():
    op.drop_column("messages", "choices")
    op.drop_column("messages", "about")
    op.execute("delete from progress_log where action = 'reopen'")
    op.drop_constraint("action_is_known", "progress_log")
    op.create_check_constraint("action_is_known", "progress_log", "action in ('done', 'snooze', 'skip')")
