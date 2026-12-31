"""'mask recovery tokens in mutation records'

Revision ID: 45c187d9adc9
Revises: 6a4dac7448fa
Create Date: 2026-12-19 18:36:00.000000

The recovery token a user resets their password with had no encoder of its own
for the event store, so the mutation records of password resets kept it in
plain text: the used one after a reset, and a still good one after a reset that
failed, on mismatched passwords say. It is masked there now; this masks the
ones already recorded.
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "45c187d9adc9"
down_revision = "6a4dac7448fa"
branch_labels = None
depends_on = None

MASK = "*" * 32


def upgrade():
    op.execute(
        f"""
        UPDATE mutation_invocation_record
        SET args = json_set(args, '$.recovery_token', '{MASK}')
        WHERE name = 'ResetPasswordUseCase'
          AND json_extract(args, '$.recovery_token') IS NOT NULL
        """  # nosec B608
    )


def downgrade():
    # The tokens are gone, which is the point.
    pass
