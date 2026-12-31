"""'occasions get the access of their person'

Revision ID: 0e8dd6a10e45
Revises: af1d9281676a
Create Date: 2026-12-20 12:09:54.532601

Occasions were made without access rights, so not even whoever made them could
tag them, and the gen skipped them: they had no birthday tasks nor time blocks.
They are now made through the ACL writer, like other children of a shareable
entity (ADR 0011). This gives every occasion that has no owner grant the access
a new one gets:

- an owner grant, with an owner status, for the owner of its person;
- an inherited status for whoever else has a live grant on the person, at the
  level of that grant;
- the search index map rows of those occasions are marked stale, so the
  backfill indexes them again with who can see them (ADR 0009).
"""

import time

from alembic import op
from sqlalchemy import Connection, text

# revision identifiers, used by Alembic.
revision = "0e8dd6a10e45"
down_revision = "af1d9281676a"
branch_labels = None
depends_on = None


# The singleton access domain (see the access_domain migration).
ACCESS_DOMAIN_REF_ID = 1
# Sentinel name for nameless leaf-support entities (jupiter.framework NOT_USED_NAME).
NOT_USED_NAME = "NOT-USED"


def _log_progress(message: str) -> None:
    print(f"[occasions get the access of their person] {message}", flush=True)


def _next_grant_ref_id(conn: Connection) -> int:
    """An id no grant has ever had, past those in the table and in the events."""
    in_table = conn.execute(text("SELECT MAX(ref_id) FROM access_grant")).scalar()
    in_events = conn.execute(
        text(
            """
            SELECT MAX(entity_ref_id) FROM mutation_entity_event
            WHERE entity_type = 'AccessGrant'
            """
        )
    ).scalar()
    return max(in_table or 0, in_events or 0) + 1


def _live_grants(conn: Connection, entity: str) -> list[tuple[int, int, str]]:
    """The live user grants on an entity, as (grant ref id, user, level)."""
    rows = conn.execute(
        text(
            """
            SELECT ref_id, user_ref_id, access_level FROM access_grant
            WHERE access_domain_ref_id = :domain
              AND entity = :entity
              AND principal = 'user'
              AND archived = :false
            ORDER BY ref_id
            """
        ),
        {"domain": ACCESS_DOMAIN_REF_ID, "entity": entity, "false": False},
    )
    return [(ref_id, user, level) for ref_id, user, level in rows]


def _insert_status(
    conn: Connection,
    entity: str,
    user_ref_id: int,
    level: str,
    reason: str,
    grant_ref_id: int,
) -> None:
    conn.execute(
        text(
            """
            DELETE FROM access_status
            WHERE access_domain_ref_id = :domain
              AND entity = :entity
              AND user_ref_id = :user
            """
        ),
        {"domain": ACCESS_DOMAIN_REF_ID, "entity": entity, "user": user_ref_id},
    )
    conn.execute(
        text(
            """
            INSERT INTO access_status (
                access_domain_ref_id, entity, user_ref_id, access_level, reason,
                access_grant_ref_id, created_time, last_modified_time
            )
            VALUES (
                :domain, :entity, :user, :level, :reason,
                :grant, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            """
        ),
        {
            "domain": ACCESS_DOMAIN_REF_ID,
            "entity": entity,
            "user": user_ref_id,
            "level": level,
            "reason": reason,
            "grant": grant_ref_id,
        },
    )


def give_occasions_the_access_of_their_person(conn: Connection) -> int:
    """Give each occasion without an owner grant the access of its person."""
    occasions = conn.execute(
        text("SELECT ref_id, person_ref_id FROM occasion ORDER BY ref_id")
    ).all()
    given = 0
    next_grant_ref_id = _next_grant_ref_id(conn)
    for occasion_ref_id, person_ref_id in occasions:
        entity = f"Occasion:std:{occasion_ref_id}"
        if any(level == "owner" for _, _, level in _live_grants(conn, entity)):
            continue
        person_grants = _live_grants(conn, f"Person:std:{person_ref_id}")
        owners = [user for _, user, level in person_grants if level == "owner"]
        if not owners:
            continue
        owner = owners[0]

        conn.execute(
            text(
                """
                INSERT INTO access_grant (
                    ref_id, version, archived, archival_reason,
                    created_time, last_modified_time, archived_time,
                    access_domain_ref_id, name, entity, access_level, principal,
                    user_ref_id
                )
                VALUES (
                    :ref_id, 1, :false, NULL,
                    CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, NULL,
                    :domain, :name, :entity, 'owner', 'user',
                    :user
                )
                """
            ),
            {
                "ref_id": next_grant_ref_id,
                "false": False,
                "domain": ACCESS_DOMAIN_REF_ID,
                "name": NOT_USED_NAME,
                "entity": entity,
                "user": owner,
            },
        )
        _insert_status(conn, entity, owner, "owner", "grant", next_grant_ref_id)
        next_grant_ref_id += 1

        for grant_ref_id, user, level in person_grants:
            if level == "owner" or user == owner:
                continue
            _insert_status(conn, entity, user, level, "inherited", grant_ref_id)

        conn.execute(
            text(
                """
                UPDATE search_entity_indexing_map
                SET index_method_version = 0
                WHERE entity_type = 'Occasion' AND entity_ref_id = :ref_id
                """
            ),
            {"ref_id": occasion_ref_id},
        )
        given += 1
    return given


def upgrade():
    start = time.monotonic()
    conn = op.get_bind()
    given = give_occasions_the_access_of_their_person(conn)
    if conn.dialect.name == "postgresql" and given:
        conn.execute(
            text(
                """
                SELECT setval(
                    pg_get_serial_sequence('access_grant', 'ref_id'),
                    COALESCE((SELECT MAX(ref_id) FROM access_grant), 1),
                    true
                )
                """
            )
        )
    _log_progress(
        f"{given} occasions given the access of their person, "
        f"took {time.monotonic() - start:.1f}s"
    )


def downgrade():
    # The grants and statuses this adds are those a new occasion gets, so there
    # is nothing safe to undo here.
    pass
