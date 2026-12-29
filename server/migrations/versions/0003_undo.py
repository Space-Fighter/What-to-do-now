"""Undo: remember how a day looked. And check the start times only at the end of a change."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('plan_changes',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('schedule_id', sa.Uuid(), nullable=False),
        sa.Column('what', sa.String(), nullable=False),
        sa.Column('before', postgresql.JSONB(), nullable=False),
        sa.Column('made_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('undone_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['schedule_id'], ['schedules.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('changes_by_user', 'plan_changes', ['user_id', 'made_at'], unique=False)

    op.drop_index('blocks_by_schedule', table_name='blocks')
    op.create_exclude_constraint('blocks_by_schedule', 'blocks',
        ('schedule_id', '='), ('start_time', '='), using='btree',
        where=sa.text('deleted_at is null'), deferrable=True, initially='DEFERRED')


def downgrade():
    op.drop_constraint('blocks_by_schedule', 'blocks')
    op.create_index('blocks_by_schedule', 'blocks', ['schedule_id', 'start_time'], unique=True, postgresql_where=sa.text('deleted_at is null'))
    op.drop_index('changes_by_user', table_name='plan_changes')
    op.drop_table('plan_changes')
