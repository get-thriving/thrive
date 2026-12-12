"""Issued license last emailed at

A self-hosted license is emailed to its buyer when it is issued (ADR 0024), and
this records that it was, so that a failed email is tried again rather than
forgotten. Licenses issued before there was a store were never meant to be
emailed, so they count as done.

Revision ID: 1746cbee34dd
Revises: 8f2df4bb2928
Create Date: 2026-12-06 10:46:38.497577

"""

from alembic import op

revision = "1746cbee34dd"
down_revision = "8f2df4bb2928"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE commerce_issued_license ADD COLUMN last_emailed_at TIMESTAMP WITH TIME ZONE"
    )
    op.execute(
        """
        UPDATE commerce_issued_license
        SET last_emailed_at = created_time
        WHERE channel = 'self-hosted'
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE commerce_issued_license DROP COLUMN last_emailed_at")
