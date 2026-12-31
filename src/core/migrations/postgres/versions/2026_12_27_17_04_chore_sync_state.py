"""'chore sync state'

A chore keeps what its inbox tasks were last generated from, `synced`, and since
when it has moved away from that, `sync_pending_since` (ADR 0029). Every chore
starts in sync: its tasks are taken to be made from what it is now.

Revision ID: 8b2e4f6a1c37
Revises: 3c7d9e1f5a20
Create Date: 2026-12-27 17:04:33.442683

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "8b2e4f6a1c37"
down_revision = "3c7d9e1f5a20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE chore ADD COLUMN synced JSONB")
    op.execute(
        "ALTER TABLE chore ADD COLUMN sync_pending_since TIMESTAMP WITH TIME ZONE"
    )
    # As ChoreSyncedState is stored, the time it was taken as the chore's last
    # change, in UTC.
    op.execute(
        """
        UPDATE chore SET synced = jsonb_build_object(
            'name', name,
            'is_key', is_key,
            'gen_params', gen_params,
            'synced_time', to_char(
                last_modified_time AT TIME ZONE 'UTC',
                'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'
            )
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE chore DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE chore DROP COLUMN synced")
