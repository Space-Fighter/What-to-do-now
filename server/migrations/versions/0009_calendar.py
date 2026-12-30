"""A copy of the phone's calendar, so that plans keep its events free."""
import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"


def upgrade():
    op.create_table(
        "calendar_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("phone_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("can_change", sa.Boolean(), nullable=False),
        sa.Column("wish", sa.String()),
        sa.CheckConstraint("end_time > start_time", name="event_end_after_start"),
        sa.CheckConstraint("wish in ('move', 'delete')", name="wish_is_known"),
        sa.UniqueConstraint("user_id", "phone_id", name="one_copy_of_each_event"),
    )
    op.create_index("calendar_by_day", "calendar_events", ["user_id", "day"])


def downgrade():
    op.drop_table("calendar_events")
