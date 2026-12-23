"""Mutation entity event unique by entity type

An entity's events are written with ON CONFLICT DO NOTHING on a unique index, so
writing them again on every save does not double them. The index left the entity
type out: ids are per type, so a change that touched two entities of different
types with the same id at once (archiving a collection and an item of it, both
id 5) kept the events of the first and silently dropped the second's. The index
now has the type, as the table's key does.

Revision ID: 9b1e7c3d2a40
Revises: 1746cbee34dd
Create Date: 2026-12-19 10:00:00.000000

"""

from alembic import op

revision = "9b1e7c3d2a40"
down_revision = "1746cbee34dd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The events table is the biggest there is, and a plain CREATE INDEX would
    # hold its writes back while it is built. CONCURRENTLY cannot run in a
    # transaction, so this one runs on its own.
    with op.get_context().autocommit_block():
        op.execute(
            """
            CREATE UNIQUE INDEX CONCURRENTLY
                IF NOT EXISTS uq_mutation_entity_event_by_entity_and_session
                ON mutation_entity_event (
                    entity_type, entity_ref_id, name, timestamp, session_index
                )
            """
        )
        # Postgres cut the old name to its first 63 characters when it made the
        # index, and cuts it the same way here.
        op.execute(
            "DROP INDEX CONCURRENTLY IF EXISTS "
            "ix_mutation_entity_event_entity_ref_id_name_timestamp_session_index"
        )


def downgrade() -> None:
    # This fails if events were kept since that the old index would have dropped.
    with op.get_context().autocommit_block():
        op.execute(
            """
            CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS
                ix_mutation_entity_event_entity_ref_id_name_timestamp_session_index
                ON mutation_entity_event (entity_ref_id, name, timestamp, session_index)
            """
        )
        op.execute(
            "DROP INDEX CONCURRENTLY IF EXISTS "
            "uq_mutation_entity_event_by_entity_and_session"
        )
