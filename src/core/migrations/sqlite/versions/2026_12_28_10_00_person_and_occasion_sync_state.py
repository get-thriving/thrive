"""'person and occasion sync state'

A person and an occasion keep what their tasks were last generated from,
`synced`, and since when they have moved away from that, `sync_pending_since`
(ADR 0029). Each starts in sync: its tasks are taken to be made from what it is
now. A person's name is its contact's.

Revision ID: 75b07e5d2412
Revises: 46bcbe7f216b
Create Date: 2026-12-28 10:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "75b07e5d2412"
down_revision = "46bcbe7f216b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE person ADD COLUMN synced JSON")
    op.execute("ALTER TABLE person ADD COLUMN sync_pending_since DATETIME")
    # As PersonSyncedState is stored: the name of the contact its link points
    # to, catch_up_params the object it already is, or null, and the time it
    # was taken as the person's last change.
    op.execute(
        """
        UPDATE person SET synced = json_object(
            'name', COALESCE(
                (
                    SELECT contact.name
                    FROM contact_link
                    JOIN contact ON contact.ref_id = CAST(
                        json_extract(contact_link.contacts_ref_ids, '$[0]')
                        AS INTEGER
                    )
                    WHERE contact_link.owner = 'Person:std:' || person.ref_id
                ),
                person.name
            ),
            'catch_up_params', json(catch_up_params),
            'synced_time', last_modified_time
        )
        """
    )
    op.execute("ALTER TABLE occasion ADD COLUMN synced JSON")
    op.execute("ALTER TABLE occasion ADD COLUMN sync_pending_since DATETIME")
    op.execute(
        """
        UPDATE occasion SET synced = json_object(
            'name', name,
            'kind', kind,
            'date', date,
            'synced_time', last_modified_time
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE occasion DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE occasion DROP COLUMN synced")
    op.execute("ALTER TABLE person DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE person DROP COLUMN synced")
