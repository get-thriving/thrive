"""'habit sync state'

A habit keeps what its inbox tasks were last generated from, `synced`, and since
when it has moved away from that, `sync_pending_since` (ADR 0029). Every habit
starts in sync: its tasks are taken to be made from what it is now.

Revision ID: 3c7d9e1f5a20
Revises: f588868f4556
Create Date: 2026-12-25 20:16:10.388005

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "3c7d9e1f5a20"
down_revision = "f588868f4556"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE habit ADD COLUMN synced JSONB")
    op.execute(
        "ALTER TABLE habit ADD COLUMN sync_pending_since TIMESTAMP WITH TIME ZONE"
    )
    # As HabitSyncedState is stored, the time it was taken as the habit's last
    # change, in UTC.
    op.execute(
        """
        UPDATE habit SET synced = jsonb_build_object(
            'name', name,
            'is_key', is_key,
            'gen_params', gen_params,
            'repeats_strategy', repeats_strategy,
            'repeats_in_period_count', repeats_in_period_count,
            'synced_time', to_char(
                last_modified_time AT TIME ZONE 'UTC',
                'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'
            )
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE habit DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE habit DROP COLUMN synced")
