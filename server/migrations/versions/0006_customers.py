"""Customers: signing in, and what each one's messages cost."""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade():
    now = sa.text("now()")
    op.add_column("users", sa.Column("email", sa.String(), nullable=True))
    op.add_column("users", sa.Column("created_at", sa.DateTime(timezone=True), server_default=now, nullable=False))
    op.create_unique_constraint("users_email_key", "users", ["email"])
    op.create_index("tokens_by_user", "api_tokens", ["user_id"])
    op.create_table("identities",
        sa.Column("provider", sa.String(), primary_key=True),
        sa.Column("subject", sa.String(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False))
    op.create_index("identities_by_user", "identities", ["user_id"])
    op.create_table("sign_ins",
        sa.Column("state_hash", sa.String(), primary_key=True),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("challenge", sa.String(), nullable=False),
        sa.Column("nonce", sa.String(), nullable=False),
        sa.Column("timezone", sa.String(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("code_hash", sa.String(), unique=True, nullable=True))
    op.create_table("email_codes",
        sa.Column("email", sa.String(), primary_key=True),
        sa.Column("code_hash", sa.String(), nullable=False),
        sa.Column("tries", sa.Integer(), server_default="0", nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=now, nullable=False))
    op.create_table("usage",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("messages", sa.Integer(), nullable=False),
        sa.Column("micros", sa.BigInteger(), nullable=False))
    op.create_index("usage_by_day", "usage", ["day"])


def downgrade():
    for table in ("usage", "email_codes", "sign_ins", "identities"):
        op.drop_table(table)
    op.drop_index("tokens_by_user", "api_tokens")
    op.drop_column("users", "created_at")
    op.drop_column("users", "email")
