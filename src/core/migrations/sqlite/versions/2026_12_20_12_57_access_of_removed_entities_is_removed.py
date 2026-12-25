"""'access of removed entities is removed'

Revision ID: 05f59678eaf3
Revises: eb99dffe7ba2
Create Date: 2026-12-20 12:57:51.106463


Removing an entity left its access behind: the grants on it, the statuses
that say who can see it, the invites to it and the requests for it. Removals
now take these with them (ADR 0011). This removes the ones left by earlier
removals: the access rows of every entity whose row is gone. An entity type
whose table cannot be found is left alone.
"""

import re
import time

from alembic import op
from sqlalchemy import Connection, inspect, text

# revision identifiers, used by Alembic.
revision = "05f59678eaf3"
down_revision = "eb99dffe7ba2"
branch_labels = None
depends_on = None


def _log_progress(message: str) -> None:
    print(f"[access of removed entities is removed] {message}", flush=True)


def _table_of(entity_type: str) -> str:
    """The table of an entity type, the way the storage names it."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", entity_type).lower()


def _entities_with_access(conn: Connection) -> set[str]:
    """Every entity some grant, status or request is about."""
    rows = conn.execute(
        text(
            """
            SELECT entity FROM access_grant
            UNION SELECT entity FROM access_status
            UNION SELECT entity FROM access_request
            """
        )
    )
    return {entity for (entity,) in rows}


def _is_gone(conn: Connection, tables: set[str], entity: str) -> bool:
    """Whether the entity a link is to was removed."""
    parts = entity.split(":")
    if len(parts) != 3 or not parts[2].isdigit():
        return False
    table = _table_of(parts[0])
    if table not in tables:
        return False
    found = conn.execute(
        text(f"SELECT 1 FROM {table} WHERE ref_id = :ref_id"),
        {"ref_id": int(parts[2])},
    ).first()
    return found is None


def remove_the_access_of_removed_entities(conn: Connection) -> int:
    """Remove the access rows of the entities that are gone, and say how many."""
    tables = set(inspect(conn).get_table_names())
    gone = sorted(
        entity
        for entity in _entities_with_access(conn)
        if _is_gone(conn, tables, entity)
    )
    for entity in gone:
        params = {"entity": entity}
        conn.execute(text("DELETE FROM access_status WHERE entity = :entity"), params)
        conn.execute(
            text(
                """
                DELETE FROM access_invite WHERE access_grant_ref_id IN (
                    SELECT ref_id FROM access_grant WHERE entity = :entity
                )
                """
            ),
            params,
        )
        conn.execute(text("DELETE FROM access_grant WHERE entity = :entity"), params)
        conn.execute(text("DELETE FROM access_request WHERE entity = :entity"), params)
    return len(gone)


def upgrade():
    start = time.monotonic()
    removed = remove_the_access_of_removed_entities(op.get_bind())
    _log_progress(
        f"the access of {removed} removed entities is gone, "
        f"took {time.monotonic() - start:.1f}s"
    )


def downgrade():
    # What this removes was about entities that are no longer there.
    pass
