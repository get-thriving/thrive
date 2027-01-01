"""What every repository of inbox tasks does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.outcome import InboxTaskOutcome
from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    CHORE,
    TODO_TASK,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
    put_task_in_status,
    store_chore_task,
    store_todo_task,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp

_TODO_1 = EntityId("901")
_TODO_2 = EntityId("902")
_CHORE_1 = EntityId("903")
_CHORE_2 = EntityId("904")


def _todo(ref_id: EntityId) -> EntityLink:
    return EntityLink.std(NamedEntityTag.TODO_TASK.value, ref_id)


def _chore(ref_id: EntityId) -> EntityLink:
    return EntityLink.std(NamedEntityTag.CHORE.value, ref_id)


def _at(day: int, hour: int = 9) -> Timestamp:
    return Timestamp.from_components(2026, 6, day, hour, 0)


def _ids(tasks: list[InboxTask]) -> list[EntityId]:
    return [task.ref_id for task in tasks]


async def repository_is(world: World, inbox_task_repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(InboxTaskRepository), inbox_task_repository)


async def tasks_are_counted_and_found_by_owner(world: World) -> None:
    """Newest first, archived ones as asked, by status and by completion."""
    old = await store_todo_task(world, _TODO_1, at=_at(1))
    new = await store_todo_task(world, _TODO_1, at=_at(3), status=InboxTaskStatus.DONE)
    by_user = await store_todo_task(
        world, _TODO_1, at=_at(2), archival_reason=JupiterArchivalReason.USER
    )
    by_gc = await store_todo_task(
        world, _TODO_1, at=_at(4), archival_reason=JupiterArchivalReason.GC
    )
    other = await store_todo_task(world, _TODO_2, at=_at(5))

    async with world.uow() as uow:
        repository = uow.get(InboxTaskRepository)
        assert await repository.count_all_for_owner(_todo(_TODO_1)) == 2
        assert await repository.count_all_for_owner(_todo(_TODO_1), True) == 4
        assert (
            await repository.count_all_for_owner(
                _todo(_TODO_1), JupiterArchivalReason.USER
            )
            == 3
        )
        assert (
            await repository.count_all_for_owner(
                _todo(_TODO_1),
                [JupiterArchivalReason.USER, JupiterArchivalReason.GC],
            )
            == 4
        )
        assert (
            await repository.count_all_for_owner([_todo(_TODO_1), _todo(_TODO_2)]) == 3
        )

        find = repository.find_all_for_owner_created_desc
        assert _ids(await find(_todo(_TODO_1))) == [new.ref_id, old.ref_id]
        assert _ids(await find(_todo(_TODO_1), allow_archived=True)) == [
            by_gc.ref_id,
            new.ref_id,
            by_user.ref_id,
            old.ref_id,
        ]
        assert _ids(
            await find(_todo(_TODO_1), allow_archived=JupiterArchivalReason.GC)
        ) == [by_gc.ref_id, new.ref_id, old.ref_id]
        assert _ids(
            await find(_todo(_TODO_1), allow_archived=[JupiterArchivalReason.USER])
        ) == [new.ref_id, by_user.ref_id, old.ref_id]
        assert _ids(await find([_todo(_TODO_1), _todo(_TODO_2)])) == [
            other.ref_id,
            new.ref_id,
            old.ref_id,
        ]
        assert _ids(
            await find(_todo(_TODO_1), filter_status=[InboxTaskStatus.NOT_STARTED])
        ) == [old.ref_id]
        assert _ids(await find(_todo(_TODO_1), filter_completed_after=_at(3))) == [
            new.ref_id
        ]
        assert _ids(await find(_todo(_TODO_1), filter_completed_after=_at(4))) == []


async def tasks_of_an_owner_come_in_pages(world: World) -> None:
    """With an offset and a limit, both or neither."""
    tasks = [await store_todo_task(world, _TODO_1, at=_at(day)) for day in (1, 2, 3)]

    async with world.uow() as uow:
        find = uow.get(InboxTaskRepository).find_all_for_owner_created_desc
        assert _ids(
            await find(_todo(_TODO_1), retrieve_offset=0, retrieve_limit=2)
        ) == [tasks[2].ref_id, tasks[1].ref_id]
        assert _ids(
            await find(_todo(_TODO_1), retrieve_offset=2, retrieve_limit=2)
        ) == [tasks[0].ref_id]
        with pytest.raises(Exception, match="limit without an offset"):
            await find(_todo(_TODO_1), retrieve_limit=2)
        with pytest.raises(Exception, match="offset without a limit"):
            await find(_todo(_TODO_1), retrieve_offset=2)
        with pytest.raises(Exception, match="non-negative"):
            await find(_todo(_TODO_1), retrieve_offset=-1, retrieve_limit=2)
        with pytest.raises(Exception, match="positive"):
            await find(_todo(_TODO_1), retrieve_offset=0, retrieve_limit=0)


async def tasks_are_found_by_the_kind_of_their_owner(world: World) -> None:
    """In the collection, newest first, by id, status and completion."""
    collection_ref_id = await inbox_task_collection_ref_id(world)
    todo = await store_todo_task(world, _TODO_1, at=_at(1))
    archived = await store_todo_task(
        world, _TODO_2, at=_at(2), archival_reason=JupiterArchivalReason.USER
    )
    chore = await store_chore_task(world, _CHORE_1, at=_at(3), completed_at=_at(4))

    async with world.uow() as uow:
        find = uow.get(InboxTaskRepository).find_all_for_parent_link_namespaces
        assert _ids(await find(collection_ref_id, [TODO_TASK])) == [todo.ref_id]
        assert _ids(await find(collection_ref_id, [TODO_TASK, CHORE])) == [
            chore.ref_id,
            todo.ref_id,
        ]
        assert _ids(
            await find(collection_ref_id, [TODO_TASK], allow_archived=True)
        ) == [
            archived.ref_id,
            todo.ref_id,
        ]
        assert _ids(
            await find(
                collection_ref_id, [TODO_TASK], allow_archived=JupiterArchivalReason.GC
            )
        ) == [todo.ref_id]
        assert _ids(
            await find(
                collection_ref_id,
                [TODO_TASK],
                allow_archived=[JupiterArchivalReason.USER],
            )
        ) == [archived.ref_id, todo.ref_id]
        assert await find(collection_ref_id, []) == []
        assert _ids(
            await find(
                collection_ref_id, [TODO_TASK, CHORE], filter_ref_ids=[todo.ref_id]
            )
        ) == [todo.ref_id]
        assert _ids(
            await find(
                collection_ref_id,
                [TODO_TASK, CHORE],
                filter_status=[InboxTaskStatus.DONE],
            )
        ) == [chore.ref_id]
        assert _ids(
            await find(
                collection_ref_id, [TODO_TASK, CHORE], filter_completed_after=_at(4)
            )
        ) == [chore.ref_id]
        assert await find(EntityId("999"), [TODO_TASK]) == []


async def tasks_are_found_by_when_they_were_last_modified(world: World) -> None:
    """From the start day, up to but not including the end day."""
    collection_ref_id = await inbox_task_collection_ref_id(world)
    early = await store_todo_task(world, _TODO_1, at=_at(1))
    middle = await store_todo_task(world, _TODO_1, at=_at(2, hour=23))
    archived = await store_todo_task(
        world, _TODO_1, at=_at(3), archival_reason=JupiterArchivalReason.USER
    )
    chore = await store_chore_task(world, _CHORE_1, at=_at(2))

    async with world.uow() as uow:
        find = uow.get(InboxTaskRepository).find_modified_in_range

        def ids(tasks: list[InboxTask]) -> set[EntityId]:
            return {task.ref_id for task in tasks}

        assert ids(await find(collection_ref_id)) == {
            early.ref_id,
            middle.ref_id,
            chore.ref_id,
        }
        assert ids(
            await find(
                collection_ref_id,
                filter_last_modified_time_start=ADate.from_str("2026-06-02"),
                filter_last_modified_time_end=ADate.from_str("2026-06-03"),
            )
        ) == {middle.ref_id, chore.ref_id}
        assert ids(
            await find(
                collection_ref_id,
                allow_archived=True,
                filter_last_modified_time_start=ADate.from_str("2026-06-02"),
            )
        ) == {middle.ref_id, chore.ref_id, archived.ref_id}
        assert ids(
            await find(collection_ref_id, allow_archived=JupiterArchivalReason.USER)
        ) == {early.ref_id, middle.ref_id, archived.ref_id, chore.ref_id}
        assert ids(
            await find(collection_ref_id, allow_archived=[JupiterArchivalReason.GC])
        ) == {early.ref_id, middle.ref_id, chore.ref_id}
        assert ids(
            await find(collection_ref_id, filter_parent_link_namespaces=[CHORE])
        ) == {chore.ref_id}
        assert ids(await find(collection_ref_id, filter_parent_link_namespaces=[])) == {
            early.ref_id,
            middle.ref_id,
            chore.ref_id,
        }
        assert ids(await find(collection_ref_id, filter_ref_ids=[early.ref_id])) == {
            early.ref_id
        }


async def completed_tasks_are_found_in_a_range_of_days(world: World) -> None:
    """Both days included, by the kind of their owner, without some ids.

    With no kind of owner, none.
    """
    collection_ref_id = await inbox_task_collection_ref_id(world)
    in_range = await store_chore_task(
        world, _CHORE_1, at=_at(1), completed_at=_at(5, 23)
    )
    on_start = await store_chore_task(
        world, _CHORE_1, at=_at(1), completed_at=_at(3, 0)
    )
    await store_chore_task(world, _CHORE_1, at=_at(1), completed_at=_at(6, 0))
    await store_chore_task(world, _CHORE_1, at=_at(4))
    todo_done = await store_todo_task(
        world, _TODO_1, at=_at(4), status=InboxTaskStatus.DONE
    )

    async with world.uow() as uow:
        find = uow.get(InboxTaskRepository).find_completed_in_range

        async def ids(
            namespaces: list[str], exclude: list[EntityId] | None = None
        ) -> set[EntityId]:
            tasks = await find(
                collection_ref_id,
                allow_archived=False,
                filter_start_completed_date=ADate.from_str("2026-06-03"),
                filter_end_completed_date=ADate.from_str("2026-06-05"),
                filter_include_parent_link_namespaces=namespaces,
                filter_exclude_ref_ids=exclude,
            )
            return {task.ref_id for task in tasks}

        assert await ids([CHORE]) == {in_range.ref_id, on_start.ref_id}
        assert await ids([CHORE, TODO_TASK]) == {
            in_range.ref_id,
            on_start.ref_id,
            todo_done.ref_id,
        }
        assert await ids([CHORE], exclude=[on_start.ref_id]) == {in_range.ref_id}
        assert await ids([]) == set()


async def the_owners_with_tasks_left_to_do_are_found(world: World) -> None:
    """Archived and completed tasks do not count."""
    await store_chore_task(world, _CHORE_1, at=_at(1))
    await store_chore_task(world, _CHORE_2, at=_at(1), completed_at=_at(2))
    await store_todo_task(
        world, _TODO_1, at=_at(1), archival_reason=JupiterArchivalReason.USER
    )
    await store_todo_task(world, _TODO_2, at=_at(1), status=InboxTaskStatus.BLOCKED)

    async with world.uow() as uow:
        find = uow.get(InboxTaskRepository).find_owner_ref_ids_with_uncompleted_tasks
        owners = [_chore(_CHORE_1), _chore(_CHORE_2), _todo(_TODO_1), _todo(_TODO_2)]
        assert await find(owners) == frozenset({_CHORE_1, _TODO_2})
        assert await find(_chore(_CHORE_1)) == frozenset({_CHORE_1})
        assert await find([]) == frozenset()


async def how_tasks_turned_out_is_found(world: World) -> None:
    """By owner, in a range of due days, both included, archived ones too."""
    await store_chore_task(world, _CHORE_1, at=_at(1), due="2026-06-09")
    await store_chore_task(world, _CHORE_1, at=_at(1), due="2026-06-10")
    await store_chore_task(
        world, _CHORE_1, at=_at(1), due="2026-06-20", completed_at=_at(12)
    )
    await store_chore_task(world, _CHORE_1, at=_at(1), due="2026-06-21")
    await store_chore_task(world, _CHORE_2, at=_at(1), due="2026-06-15")
    given_up = await put_task_in_status(
        world,
        await store_chore_task(world, _TODO_1, at=_at(1), due="2026-06-15"),
        InboxTaskStatus.NOT_DONE,
    )
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            given_up.mark_archived(world.domain_context(), JupiterArchivalReason.GC)
        )

    async with world.uow() as uow:
        find = uow.get(InboxTaskRepository).find_outcomes_for_owners
        start, end = ADate.from_str("2026-06-10"), ADate.from_str("2026-06-20")
        outcomes = await find([_chore(_CHORE_1), _chore(_TODO_1)], start, end)
        assert await find([], start, end) == []

    assert sorted(outcomes, key=lambda o: o.due_date) == [
        InboxTaskOutcome(_chore(_CHORE_1), start, None),
        InboxTaskOutcome(_chore(_TODO_1), ADate.from_str("2026-06-15"), None),
        InboxTaskOutcome(_chore(_CHORE_1), end, _at(12)),
    ]
