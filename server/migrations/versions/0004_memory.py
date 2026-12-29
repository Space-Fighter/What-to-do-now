"""Memory: facts, fixed times, and texts with embeddings. The old notes become texts."""
import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None

NOW = sa.text('now()')


def upgrade():
    op.execute('create extension if not exists vector')
    op.add_column('blocks', sa.Column('pinned', sa.Boolean(), server_default='false', nullable=False))
    op.create_table('facts',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('body', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('replaced_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('facts_by_user', 'facts', ['user_id', 'created_at'], unique=False)
    op.create_table('commitments',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('weekday', sa.Integer(), nullable=False),
        sa.Column('start_time', sa.Time(), nullable=False),
        sa.Column('end_time', sa.Time(), nullable=False),
        sa.Column('first_day', sa.Date(), nullable=True),
        sa.Column('last_day', sa.Date(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint('end_time > start_time', name='fixed_end_after_start'),
        sa.CheckConstraint('weekday between 1 and 7', name='weekday_exists'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('commitments_by_user', 'commitments', ['user_id'], unique=False)
    op.create_table('documents',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('kind', sa.String(), nullable=False),
        sa.Column('title', sa.String(), nullable=True),
        sa.Column('body', sa.String(), nullable=False),
        sa.Column('last_day', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind in ('note', 'file')", name='document_kind_is_known'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('documents_by_user', 'documents', ['user_id', 'kind', 'created_at'], unique=False)
    op.create_table('chunks',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('document_id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('body', sa.String(), nullable=False),
        sa.Column('embedding', Vector(384), nullable=True),
        sa.Column('words', postgresql.TSVECTOR(), sa.Computed("to_tsvector('english', body)", persisted=True), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('chunks_by_user', 'chunks', ['user_id'], unique=False)
    op.create_index('chunks_by_words', 'chunks', ['words'], unique=False, postgresql_using='gin')
    op.create_index('chunks_to_embed', 'chunks', ['id'], unique=False, postgresql_where=sa.text('embedding is null'))

    # A note is one document with one piece. The server fills in the embeddings when it starts.
    op.execute("insert into documents (id, user_id, kind, body, created_at) select id, user_id, 'note', body, created_at from notes")
    op.execute('insert into chunks (id, document_id, user_id, position, body) select gen_random_uuid(), id, user_id, 0, body from notes')
    op.drop_index('notes_by_user', table_name='notes')
    op.drop_table('notes')


def downgrade():
    op.drop_column('blocks', 'pinned')
    op.create_table('notes',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('body', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('notes_by_user', 'notes', ['user_id', 'created_at'], unique=False)
    op.execute("insert into notes select id, user_id, body, created_at from documents where kind = 'note' and deleted_at is null")
    for table in ('chunks', 'documents', 'commitments', 'facts'):
        op.drop_table(table)
