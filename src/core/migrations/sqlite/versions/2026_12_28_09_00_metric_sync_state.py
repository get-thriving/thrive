"""'metric sync state'

A metric keeps what its collection tasks were last generated from, `synced`,
and since when it has moved away from that, `sync_pending_since` (ADR 0029).
Every metric starts in sync: its tasks are taken to be made from what it is now.

Revision ID: 46bcbe7f216b
Revises: a07f079082ef
Create Date: 2026-12-28 09:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "46bcbe7f216b"
down_revision = "a07f079082ef"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE metric ADD COLUMN synced JSON")
    op.execute("ALTER TABLE metric ADD COLUMN sync_pending_since DATETIME")
    # As MetricSyncedState is stored: collection_params the object it already
    # is, or null, the time it was taken as the metric's last change.
    op.execute(
        """
        UPDATE metric SET synced = json_object(
            'name', name,
            'collection_params', json(collection_params),
            'synced_time', last_modified_time
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE metric DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE metric DROP COLUMN synced")
