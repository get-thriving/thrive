"""User role

Adds the `role` of a user, `standard` or `admin`. Everyone starts as standard,
and the oldest user who is still around becomes the admin, so that existing
instances have one. App store review accounts are never made admin.

Revision ID: fd101eafd1f2
Revises: 9f0754d464ec
Create Date: 2026-11-28 00:05:39.066932

"""

import sqlalchemy as sa
from alembic import op

revision = "fd101eafd1f2"
down_revision = "9f0754d464ec"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("user") as batch_op:
        batch_op.add_column(
            sa.Column(
                "role",
                sa.String(),
                nullable=False,
                server_default="standard",
            )
        )
    op.execute(
        """
        UPDATE "user" SET role = 'admin'
        WHERE ref_id = (
            SELECT MIN(ref_id) FROM "user"
            WHERE archived = 0 AND category = 'standard'
        )
    """
    )


def downgrade() -> None:
    with op.batch_alter_table("user") as batch_op:
        batch_op.drop_column("role")
