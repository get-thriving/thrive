"""'person and occasion sync state'

A person and an occasion keep what their tasks were last generated from,
`synced`, and since when they have moved away from that, `sync_pending_since`
(ADR 0029). Each starts in sync: its tasks are taken to be made from what it is
now. A person's name is its contact's.

Revision ID: 24c26bad25fa
Revises: 635ef1916a35
Create Date: 2026-12-28 10:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "24c26bad25fa"
down_revision = "635ef1916a35"
branch_labels = None
depends_on = None

_SYNCED_TIME = """to_char(
    last_modified_time AT TIME ZONE 'UTC',
    'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'
)"""


def upgrade() -> None:
    op.execute("ALTER TABLE person ADD COLUMN synced JSONB")
    op.execute(
        "ALTER TABLE person ADD COLUMN sync_pending_since TIMESTAMP WITH TIME ZONE"
    )
    # As PersonSyncedState is stored: the name of the contact its link points
    # to, and the time it was taken as the person's last change, in UTC.
    op.execute(
        f"""
        UPDATE person SET synced = jsonb_build_object(
            'name', COALESCE(
                (
                    SELECT contact.name
                    FROM contact_link
                    JOIN contact ON contact.ref_id = (
                        contact_link.contacts_ref_ids->>0
                    )::INTEGER
                    WHERE contact_link.owner = 'Person:std:' || person.ref_id
                ),
                person.name
            ),
            'catch_up_params', catch_up_params,
            'synced_time', {_SYNCED_TIME}
        )
        """
    )
    op.execute("ALTER TABLE occasion ADD COLUMN synced JSONB")
    op.execute(
        "ALTER TABLE occasion ADD COLUMN sync_pending_since TIMESTAMP WITH TIME ZONE"
    )
    op.execute(
        f"""
        UPDATE occasion SET synced = jsonb_build_object(
            'name', name,
            'kind', kind,
            'date', date,
            'synced_time', {_SYNCED_TIME}
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE occasion DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE occasion DROP COLUMN synced")
    op.execute("ALTER TABLE person DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE person DROP COLUMN synced")
