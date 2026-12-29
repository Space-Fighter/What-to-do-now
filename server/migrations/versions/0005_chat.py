"""The chat inside the app: messages, and a trace of what the assistant did for each."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('messages',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('role', sa.String(), nullable=False),
        sa.Column('body', sa.String(), nullable=False),
        sa.Column('reply_to', sa.Uuid(), nullable=True),
        sa.Column('needs_yes', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('changed', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('clock_timestamp()'), nullable=False),
        sa.CheckConstraint("role in ('me', 'assistant')", name='role_is_known'),
        sa.ForeignKeyConstraint(['reply_to'], ['messages.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('reply_to')
    )
    op.create_index('messages_by_user', 'messages', ['user_id', 'at'], unique=False)
    op.create_table('traces',
        sa.Column('message_id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('route', sa.String(), nullable=False),
        sa.Column('model', sa.String(), nullable=True),
        sa.Column('steps', sa.Integer(), nullable=False),
        sa.Column('tools', postgresql.JSONB(), nullable=False),
        sa.Column('tokens', postgresql.JSONB(), nullable=False),
        sa.Column('ms', postgresql.JSONB(), nullable=False),
        sa.Column('error', sa.String(), nullable=True),
        sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['message_id'], ['messages.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('message_id')
    )
    op.create_index('traces_by_time', 'traces', ['at'], unique=False)
    op.add_column('plan_changes', sa.Column('message_id', sa.Uuid(), nullable=True))


def downgrade():
    op.drop_column('plan_changes', 'message_id')
    op.drop_table('traces')
    op.drop_table('messages')
