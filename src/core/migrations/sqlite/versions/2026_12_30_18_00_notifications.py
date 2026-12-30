"""'notifications'

When users get their nudges, which of their devices get them, and what was decided
about each (ADR 0032). Existing users start with the default times, and with
notifications off on every device.

Revision ID: 4c7e19fa60d3
Revises: 8f3c1ad6b2e4
Create Date: 2026-12-30 18:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "4c7e19fa60d3"
down_revision = "8f3c1ad6b2e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE notification_settings (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            user_ref_id INTEGER NOT NULL,
            habits_of_the_day_time VARCHAR(5) NOT NULL,
            streak_last_call_time VARCHAR(5) NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )
    op.execute(
        """
        CREATE UNIQUE INDEX ix_notification_settings_user_ref_id
        ON notification_settings (user_ref_id)
        """
    )
    op.execute(
        """
        INSERT INTO notification_settings (
            version,
            archived,
            archival_reason,
            created_time,
            last_modified_time,
            archived_time,
            user_ref_id,
            habits_of_the_day_time,
            streak_last_call_time
        )
        SELECT
            1,
            archived,
            archival_reason,
            created_time,
            created_time,
            archived_time,
            ref_id,
            '19:00',
            '21:30'
        FROM "user"
        """
    )
    op.execute(
        """
        CREATE TABLE device_notification_settings (
            device_ref_id INTEGER NOT NULL,
            user_ref_id INTEGER NOT NULL,
            kinds JSON NOT NULL,
            push_address VARCHAR,
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            PRIMARY KEY (device_ref_id),
            FOREIGN KEY (device_ref_id) REFERENCES device (ref_id),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )
    op.execute(
        """
        CREATE INDEX ix_device_notification_settings_user_ref_id
        ON device_notification_settings (user_ref_id)
        """
    )
    op.execute(
        """
        CREATE INDEX ix_device_notification_settings_push_address
        ON device_notification_settings (push_address)
        """
    )
    op.execute(
        """
        CREATE TABLE notification_log_entry (
            user_ref_id INTEGER NOT NULL,
            kind VARCHAR(32) NOT NULL,
            date DATE NOT NULL,
            outcome VARCHAR(32) NOT NULL,
            deliveries JSON NOT NULL,
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            PRIMARY KEY (user_ref_id, kind, date),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE notification_log_entry")
    op.execute("DROP TABLE device_notification_settings")
    op.execute("DROP TABLE notification_settings")
