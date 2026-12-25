"""'crm timestamps have a time zone'

Revision ID: f588868f4556
Revises: f370264aa01e
Create Date: 2026-12-24 10:00:00.000000


Every timestamp column is TIMESTAMP WITH TIME ZONE, as the repositories declare
it, but those of the CRM domain and of the CRM indexing map were made as plain
TIMESTAMP. A time written to them was turned into the local time of the
database session, and one read back had no time zone; a repository that read
the schema from the database could not write them at all.

The columns take a time zone. What they hold was written in UTC.
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "f588868f4556"
down_revision = "f370264aa01e"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("crm_domain", "created_time"),
    ("crm_domain", "last_modified_time"),
    ("crm_domain", "archived_time"),
    ("crm_entity_indexing_map", "created_time"),
    ("crm_entity_indexing_map", "last_modified_time"),
)


def upgrade():
    for table, column in _COLUMNS:
        op.execute(
            f"ALTER TABLE {table} ALTER COLUMN {column} "
            f"TYPE TIMESTAMP WITH TIME ZONE USING {column} AT TIME ZONE 'UTC'"
        )


def downgrade():
    for table, column in _COLUMNS:
        op.execute(
            f"ALTER TABLE {table} ALTER COLUMN {column} "
            f"TYPE TIMESTAMP USING {column} AT TIME ZONE 'UTC'"
        )
