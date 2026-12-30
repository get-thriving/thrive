"""'notification kinds of the user'

The user has the kinds of nudges they get, on all of their devices, and a device has
just the one switch (ADR 0032). Everybody starts with every kind, as devices did, and
a device that had no kind at all is off.

Revision ID: 9d2b6f41ce78
Revises: 4c7e19fa60d3
Create Date: 2026-12-30 22:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "9d2b6f41ce78"
down_revision = "4c7e19fa60d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE notification_settings
        ADD COLUMN wants_habits_of_the_day BOOLEAN NOT NULL DEFAULT 1
        """
    )
    op.execute(
        """
        ALTER TABLE notification_settings
        ADD COLUMN wants_streak_last_call BOOLEAN NOT NULL DEFAULT 1
        """
    )
    op.execute(
        """
        ALTER TABLE device_notification_settings
        ADD COLUMN is_on BOOLEAN NOT NULL DEFAULT 1
        """
    )
    op.execute(
        """
        UPDATE device_notification_settings SET is_on = json_array_length(kinds) > 0
        """
    )
    op.execute("ALTER TABLE device_notification_settings DROP COLUMN kinds")


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE device_notification_settings
        ADD COLUMN kinds JSON NOT NULL DEFAULT '[]'
        """
    )
    op.execute(
        """
        UPDATE device_notification_settings
        SET kinds = CASE WHEN is_on THEN json_array('habits-of-the-day', 'streak-last-call') ELSE json_array() END
        """
    )
    op.execute("ALTER TABLE device_notification_settings DROP COLUMN is_on")
    op.execute("ALTER TABLE notification_settings DROP COLUMN wants_streak_last_call")
    op.execute("ALTER TABLE notification_settings DROP COLUMN wants_habits_of_the_day")
