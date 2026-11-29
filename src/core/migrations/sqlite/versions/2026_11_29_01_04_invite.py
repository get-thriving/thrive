"""Invite

Adds the invites that admins send to let someone sign up on an instance. An
invite is for one email address, has a random id that its link carries, and
runs out after a while. The user columns are plain ids, without foreign keys:
an invite outlives the users it names, and a user who never finished setting up
can be destroyed.

Revision ID: 4083c4a57dc2
Revises: fd101eafd1f2
Create Date: 2026-11-29 01:04:15.930050

"""

from alembic import op

revision = "4083c4a57dc2"
down_revision = "fd101eafd1f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE invite (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            external_id VARCHAR NOT NULL,
            email_address VARCHAR NOT NULL,
            note VARCHAR,
            invited_by_user_ref_id INTEGER NOT NULL,
            expires_time DATETIME NOT NULL,
            used_by_user_ref_id INTEGER,
            PRIMARY KEY (ref_id)
        )
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_invite_external_id
        ON invite (external_id)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE invite")
