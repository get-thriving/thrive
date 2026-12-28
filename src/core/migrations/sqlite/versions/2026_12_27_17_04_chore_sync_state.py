"""'chore sync state'

A chore keeps what its inbox tasks were last generated from, `synced`, and since
when it has moved away from that, `sync_pending_since` (ADR 0029). Every chore
starts in sync: its tasks are taken to be made from what it is now.

Revision ID: a07f079082ef
Revises: 6f49adfbdbcf
Create Date: 2026-12-27 17:04:33.442683

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "a07f079082ef"
down_revision = "6f49adfbdbcf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE chore ADD COLUMN synced JSON")
    op.execute("ALTER TABLE chore ADD COLUMN sync_pending_since DATETIME")
    # As ChoreSyncedState is stored: is_key a JSON boolean, gen_params the
    # object it already is, the time it was taken as the chore's last change.
    op.execute(
        """
        UPDATE chore SET synced = json_object(
            'name', name,
            'is_key', json(CASE WHEN is_key THEN 'true' ELSE 'false' END),
            'gen_params', json(gen_params),
            'synced_time', last_modified_time
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE chore DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE chore DROP COLUMN synced")
