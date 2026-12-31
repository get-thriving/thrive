"""'device'

The devices a user uses Thrive on (ADR 0031). It starts empty: a device registers
the next time the user opens their workspace on it.

Revision ID: 8f3c1ad6b2e4
Revises: 5d1b7c90e3fa
Create Date: 2026-12-30 12:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "8f3c1ad6b2e4"
down_revision = "5d1b7c90e3fa"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE device (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            user_ref_id INTEGER NOT NULL,
            name VARCHAR NOT NULL,
            has_chosen_name BOOLEAN NOT NULL,
            device_id VARCHAR(64) NOT NULL,
            app_shell VARCHAR(32) NOT NULL,
            app_platform VARCHAR(32) NOT NULL,
            app_distribution VARCHAR(32) NOT NULL,
            app_version VARCHAR(32) NOT NULL,
            last_seen_on DATE NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )
    op.execute(
        """
        CREATE UNIQUE INDEX ix_device_user_ref_id_device_id
        ON device (user_ref_id, device_id)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE device")
