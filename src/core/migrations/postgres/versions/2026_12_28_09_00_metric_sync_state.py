"""'metric sync state'

A metric keeps what its collection tasks were last generated from, `synced`,
and since when it has moved away from that, `sync_pending_since` (ADR 0029).
Every metric starts in sync: its tasks are taken to be made from what it is now.

Revision ID: 635ef1916a35
Revises: 8b2e4f6a1c37
Create Date: 2026-12-28 09:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "635ef1916a35"
down_revision = "8b2e4f6a1c37"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE metric ADD COLUMN synced JSONB")
    op.execute(
        "ALTER TABLE metric ADD COLUMN sync_pending_since TIMESTAMP WITH TIME ZONE"
    )
    # As MetricSyncedState is stored, the time it was taken as the metric's last
    # change, in UTC.
    op.execute(
        """
        UPDATE metric SET synced = jsonb_build_object(
            'name', name,
            'collection_params', collection_params,
            'synced_time', to_char(
                last_modified_time AT TIME ZONE 'UTC',
                'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'
            )
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE metric DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE metric DROP COLUMN synced")
