"""'habit sync state'

A habit keeps what its inbox tasks were last generated from, `synced`, and since
when it has moved away from that, `sync_pending_since` (ADR 0029). Every habit
starts in sync: its tasks are taken to be made from what it is now.

Revision ID: 6f49adfbdbcf
Revises: 05f59678eaf3
Create Date: 2026-12-25 20:16:10.388005

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "6f49adfbdbcf"
down_revision = "05f59678eaf3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE habit ADD COLUMN synced JSON")
    op.execute("ALTER TABLE habit ADD COLUMN sync_pending_since DATETIME")
    # As HabitSyncedState is stored: is_key a JSON boolean, gen_params the
    # object it already is, the time it was taken as the habit's last change.
    op.execute(
        """
        UPDATE habit SET synced = json_object(
            'name', name,
            'is_key', json(CASE WHEN is_key THEN 'true' ELSE 'false' END),
            'gen_params', json(gen_params),
            'repeats_strategy', repeats_strategy,
            'repeats_in_period_count', repeats_in_period_count,
            'synced_time', last_modified_time
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE habit DROP COLUMN sync_pending_since")
    op.execute("ALTER TABLE habit DROP COLUMN synced")
