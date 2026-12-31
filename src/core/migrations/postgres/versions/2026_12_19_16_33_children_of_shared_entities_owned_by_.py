"""'children of shared entities owned by the parent owner'

Revision ID: 0b8cd4fb9262
Revises: 9b1e7c3d2a40
Create Date: 2026-12-19 16:33:35.140993

What a collaborator made inside an entity shared with them (an item of a smart
list, an entry of a metric, an event of a schedule stream, a doc or a directory
in a directory, ...) used to be owned by them, and the owner of what it was made
in got no access to it. It is now owned by the owner of that entity (ADR 0011).
This gives every such child that already exists to the owner of its parent:

- the child's owner grant goes to the parent's owner, with an owner status;
- whoever owned it keeps the access their grant on the parent gives them, as an
  inherited status, as they would if they made it now, and nothing if they have
  no grant on the parent any more;
- a directory or a doc is filed in the workspace of the directory it is in, the
  doc's note with it, as new ones are;
- the search index map rows of the children are marked stale, so the backfill
  indexes them again with who can see them now (ADR 0009).

It goes by where a child is now, so a doc, a directory or a schedule event that
was moved into someone else's shared entity is given to them too.
"""

import time
from dataclasses import dataclass

from alembic import op
from sqlalchemy import Connection, text

# revision identifiers, used by Alembic.
revision = "0b8cd4fb9262"
down_revision = "9b1e7c3d2a40"
branch_labels = None
depends_on = None


# The singleton access domain (see the access_domain migration).
ACCESS_DOMAIN_REF_ID = 1

# The children that hang off a shareable entity by a link, as (child type, child
# table, column with the parent's ref id, parent type). Frozen snapshot of the
# model at this revision: the crown entities, but leaf support ones, whose parent
# or owning stream is in ALLOWED_SHARED_ACCESS_OWNER_TYPES.
LINKED_CHILDREN = (
    (
        "HabitStreakInactivePeriod",
        "habit_streak_inactive_period",
        "habit_ref_id",
        "Habit",
    ),
    ("MetricEntry", "metric_entry", "metric_ref_id", "Metric"),
    ("Occasion", "occasion", "person_ref_id", "Person"),
    (
        "ScheduleEventFullDays",
        "schedule_event_full_days",
        "schedule_stream_ref_id",
        "ScheduleStream",
    ),
    (
        "ScheduleEventInDay",
        "schedule_event_in_day",
        "schedule_stream_ref_id",
        "ScheduleStream",
    ),
    ("SmartListItem", "smart_list_item", "smart_list_ref_id", "SmartList"),
    ("TimePlanActivity", "time_plan_activity", "time_plan_ref_id", "TimePlan"),
)

LEVEL_RANK = {"reader": 0, "commenter": 1, "writer": 2}


@dataclass
class _Counts:
    reassigned: int = 0
    kept_access: int = 0
    lost_access: int = 0
    refiled: int = 0


def _log_progress(message: str) -> None:
    print(f"[children owned by the parent owner] {message}", flush=True)


def _link(the_type: str, ref_id: int) -> str:
    return f"{the_type}:std:{ref_id}"


def _owners(conn: Connection) -> dict[str, tuple[int, int]]:
    """The live owner grant of every entity, as entity -> (grant ref id, user)."""
    rows = conn.execute(
        text(
            """
            SELECT ref_id, entity, user_ref_id FROM access_grant
            WHERE access_domain_ref_id = :domain
              AND access_level = 'owner'
              AND principal = 'user'
              AND archived = :false
            ORDER BY ref_id
            """
        ),
        {"domain": ACCESS_DOMAIN_REF_ID, "false": False},
    )
    return {entity: (ref_id, user) for ref_id, entity, user in rows}


def _shared_grant(
    conn: Connection, entities: list[str], user_ref_id: int
) -> tuple[str, int] | None:
    """The strongest live grant short of owner a user has on any of the entities."""
    best: tuple[str, int] | None = None
    for entity in entities:
        rows = conn.execute(
            text(
                """
                SELECT access_level, ref_id FROM access_grant
                WHERE access_domain_ref_id = :domain
                  AND entity = :entity
                  AND principal = 'user'
                  AND user_ref_id = :user
                  AND archived = :false
                  AND access_level != 'owner'
                """
            ),
            {
                "domain": ACCESS_DOMAIN_REF_ID,
                "entity": entity,
                "user": user_ref_id,
                "false": False,
            },
        )
        for level, ref_id in rows:
            if best is None or LEVEL_RANK[level] > LEVEL_RANK[best[0]]:
                best = (level, ref_id)
    return best


def _give_to_owner(
    conn: Connection,
    counts: _Counts,
    child_type: str,
    child_ref_id: int,
    old_grant: tuple[int, int],
    new_owner: int,
    sources: list[str],
) -> None:
    """Move the child's owner grant to the new owner, keeping the old one's access."""
    entity = _link(child_type, child_ref_id)
    old_grant_ref_id, old_owner = old_grant
    params = {"domain": ACCESS_DOMAIN_REF_ID, "entity": entity}

    existing = conn.execute(
        text(
            """
            SELECT ref_id FROM access_grant
            WHERE access_domain_ref_id = :domain
              AND entity = :entity
              AND principal = 'user'
              AND user_ref_id = :user
            """
        ),
        {**params, "user": new_owner},
    ).scalar_one_or_none()
    if existing is None:
        # The grant row changes hands, which keeps its id.
        conn.execute(
            text(
                """
                UPDATE access_grant
                SET user_ref_id = :user,
                    version = version + 1,
                    last_modified_time = CURRENT_TIMESTAMP
                WHERE ref_id = :ref_id
                """
            ),
            {"user": new_owner, "ref_id": old_grant_ref_id},
        )
        new_grant_ref_id = old_grant_ref_id
    else:
        # The new owner was given something on the child already: make that the
        # owner grant, and revoke the old owner's.
        conn.execute(
            text(
                """
                UPDATE access_grant
                SET access_level = 'owner',
                    archived = :false,
                    archival_reason = NULL,
                    archived_time = NULL,
                    version = version + 1,
                    last_modified_time = CURRENT_TIMESTAMP
                WHERE ref_id = :ref_id
                """
            ),
            {"ref_id": existing, "false": False},
        )
        conn.execute(
            text(
                """
                UPDATE access_grant
                SET archived = :true,
                    archival_reason = 'user',
                    archived_time = CURRENT_TIMESTAMP,
                    version = version + 1,
                    last_modified_time = CURRENT_TIMESTAMP
                WHERE ref_id = :ref_id
                """
            ),
            {"ref_id": old_grant_ref_id, "true": True},
        )
        new_grant_ref_id = existing

    conn.execute(
        text(
            """
            DELETE FROM access_status
            WHERE access_domain_ref_id = :domain
              AND entity = :entity
              AND user_ref_id IN (:old_owner, :new_owner)
            """
        ),
        {**params, "old_owner": old_owner, "new_owner": new_owner},
    )
    _insert_status(conn, entity, new_owner, "owner", "grant", new_grant_ref_id)

    kept = _shared_grant(conn, sources, old_owner)
    if kept is None:
        counts.lost_access += 1
    else:
        level, grant_ref_id = kept
        _insert_status(conn, entity, old_owner, level, "inherited", grant_ref_id)
        counts.kept_access += 1

    conn.execute(
        text(
            """
            UPDATE search_entity_indexing_map
            SET index_method_version = 0
            WHERE entity_type = :type AND entity_ref_id = :ref_id
            """
        ),
        {"type": child_type, "ref_id": child_ref_id},
    )
    counts.reassigned += 1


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


def _linked_children(
    conn: Connection, owners: dict[str, tuple[int, int]], counts: _Counts
) -> None:
    for child_type, table, column, parent_type in LINKED_CHILDREN:
        rows = conn.execute(
            text(
                f'SELECT ref_id, "{column}" FROM "{table}" '  # nosec B608
                f'WHERE "{column}" IS NOT NULL'
            )
        ).all()
        before = counts.reassigned
        for child_ref_id, parent_ref_id in rows:
            parent = _link(parent_type, parent_ref_id)
            parent_owner = owners.get(parent)
            child_owner = owners.get(_link(child_type, child_ref_id))
            if parent_owner is None or child_owner is None:
                continue
            if child_owner[1] == parent_owner[1]:
                continue
            _give_to_owner(
                conn,
                counts,
                child_type,
                child_ref_id,
                child_owner,
                parent_owner[1],
                [parent],
            )
        if counts.reassigned > before:
            _log_progress(f"{table}: {counts.reassigned - before} given to the owner")


def _docs_and_dirs(
    conn: Connection, owners: dict[str, tuple[int, int]], counts: _Counts
) -> None:
    """Directories from the top down, so each is in step with the one it is in."""
    dirs = {
        ref_id: (parent_dir_ref_id, doc_collection_ref_id)
        for ref_id, parent_dir_ref_id, doc_collection_ref_id in conn.execute(
            text("SELECT ref_id, parent_dir_ref_id, doc_collection_ref_id FROM dir")
        )
    }
    workspace_of_doc_collection = dict(
        conn.execute(text("SELECT ref_id, workspace_ref_id FROM doc_collection")).all()
    )
    note_collection_of_workspace = {
        workspace_ref_id: ref_id
        for ref_id, workspace_ref_id in conn.execute(
            text("SELECT ref_id, workspace_ref_id FROM note_collection")
        )
    }

    def ancestors(dir_ref_id: int) -> list[str]:
        chain = []
        current: int | None = dir_ref_id
        while current is not None and current in dirs and len(chain) <= len(dirs):
            chain.append(_link("Dir", current))
            current = dirs[current][0]
        return chain

    def follow(
        child_type: str, child_ref_id: int, parent_dir_ref_id: int, collection: int
    ) -> int:
        """Give the child to the owner of its directory; its collection after."""
        parent = _link("Dir", parent_dir_ref_id)
        parent_owner = owners.get(parent)
        child_owner = owners.get(_link(child_type, child_ref_id))
        if (
            parent_owner is not None
            and child_owner is not None
            and child_owner[1] != parent_owner[1]
        ):
            _give_to_owner(
                conn,
                counts,
                child_type,
                child_ref_id,
                child_owner,
                parent_owner[1],
                ancestors(parent_dir_ref_id),
            )
            owners[_link(child_type, child_ref_id)] = (
                child_owner[0],
                parent_owner[1],
            )

        parent_collection = dirs[parent_dir_ref_id][1]
        if collection == parent_collection:
            return collection
        table = "dir" if child_type == "Dir" else "doc"
        conn.execute(
            text(
                f"UPDATE {table} SET doc_collection_ref_id = :collection, "  # nosec B608
                "version = version + 1, last_modified_time = CURRENT_TIMESTAMP "
                "WHERE ref_id = :ref_id"
            ),
            {"collection": parent_collection, "ref_id": child_ref_id},
        )
        note_collection = note_collection_of_workspace.get(
            workspace_of_doc_collection.get(parent_collection)
        )
        if child_type == "Doc" and note_collection is not None:
            conn.execute(
                text(
                    "UPDATE note SET note_collection_ref_id = :collection, "
                    "version = version + 1, last_modified_time = CURRENT_TIMESTAMP "
                    "WHERE owner = :owner"
                ),
                {"collection": note_collection, "owner": _link("Doc", child_ref_id)},
            )
        counts.refiled += 1
        return parent_collection

    children: dict[int, list[int]] = {}
    for ref_id, (parent_dir_ref_id, _) in dirs.items():
        if parent_dir_ref_id is not None and parent_dir_ref_id in dirs:
            children.setdefault(parent_dir_ref_id, []).append(ref_id)
    pending = [ref_id for ref_id, (parent, _) in dirs.items() if parent is None]
    while pending:
        parent_dir_ref_id = pending.pop()
        for ref_id in sorted(children.get(parent_dir_ref_id, [])):
            collection = follow("Dir", ref_id, parent_dir_ref_id, dirs[ref_id][1])
            dirs[ref_id] = (parent_dir_ref_id, collection)
            pending.append(ref_id)

    for ref_id, parent_dir_ref_id, collection in conn.execute(
        text(
            "SELECT ref_id, parent_dir_ref_id, doc_collection_ref_id FROM doc "
            "ORDER BY ref_id"
        )
    ).all():
        if parent_dir_ref_id in dirs:
            follow("Doc", ref_id, parent_dir_ref_id, collection)


def give_children_to_the_parent_owner(conn: Connection) -> _Counts:
    """Do the whole migration on a connection, which tests can call too."""
    owners = _owners(conn)
    counts = _Counts()
    _linked_children(conn, owners, counts)
    _docs_and_dirs(conn, owners, counts)
    return counts


def upgrade():
    start = time.monotonic()
    counts = give_children_to_the_parent_owner(op.get_bind())
    _log_progress(
        f"{counts.reassigned} children given to the owner of their parent "
        f"({counts.kept_access} makers kept their access through the parent, "
        f"{counts.lost_access} had none left), {counts.refiled} docs and "
        f"directories filed with their directory, in "
        f"{time.monotonic() - start:.1f}s"
    )


def downgrade():
    # Who made each child is not kept apart from who owns it, so there is
    # nothing safe to undo here.
    pass
