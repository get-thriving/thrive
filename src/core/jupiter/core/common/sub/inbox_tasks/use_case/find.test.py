"""Tests for finding the inbox tasks of a workspace."""

import pytest
from jupiter.core.apps.prm.sub.person.use_case.archive import (
    PersonArchiveArgs,
    PersonArchiveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    person_link,
    regen,
    tasks_of,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    BIG_PLAN,
    CHORE,
    EMAIL_TASK,
    SLACK_TASK,
    TODO_TASK,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
    a_chore_task,
    a_todo_task,
)
from jupiter.core.common.sub.inbox_tasks.use_case.archive import (
    InboxTaskArchiveArgs,
    InboxTaskArchiveUseCase,
)
from jupiter.core.common.sub.inbox_tasks.use_case.find import (
    InboxTaskFindArgs,
    InboxTaskFindResult,
    InboxTaskFindUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World,
    *,
    allow_archived: bool | None = None,
    just_workable: bool | None = None,
    just_user: bool | None = None,
    just_generated: bool | None = None,
    ref_ids: list[EntityId] | None = None,
    namespaces: list[str] | None = None,
    source_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> InboxTaskFindResult:
    return await world.execute(
        InboxTaskFindUseCase,
        InboxTaskFindArgs(
            allow_archived=allow_archived,
            filter_just_workable=just_workable,
            filter_just_user=just_user,
            filter_just_generated=just_generated,
            filter_ref_ids=ref_ids,
            filter_namespace=namespaces,
            filter_source_entity_ref_ids=source_ref_ids,
        ),
        as_user=as_user,
    )


def _ids(result: InboxTaskFindResult) -> set[EntityId]:
    return {entry.inbox_task.ref_id for entry in result.entries}


async def _mark_done(world: World, task: InboxTask) -> None:
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            task.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.change_to(InboxTaskStatus.DONE),
                is_key=UpdateAction.do_nothing(),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.do_nothing(),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.do_nothing(),
            )
        )


async def test_the_tasks_of_the_workspace_come_with_their_sources(world: World) -> None:
    """Each entry carries the entity the task is for."""
    before = _ids(await _find(world))
    todo = await a_todo_task(world)
    chore = await a_chore_task(world)
    big_plan = await a_big_plan(world)
    plan_task = await a_big_plan_task(world, big_plan)

    result = await _find(world)

    assert _ids(result) - before == {todo.ref_id, chore.ref_id, plan_task.ref_id}
    entries = {entry.inbox_task.ref_id: entry for entry in result.entries}
    todo_entry = entries[todo.ref_id]
    assert todo_entry.todo_task is not None
    assert todo_entry.owner.ref_id == world.user_ref_id
    chore_entry = entries[chore.ref_id]
    assert chore_entry.chore is not None
    assert chore_entry.chore.ref_id == chore.owner.ref_id
    plan_entry = entries[plan_task.ref_id]
    assert plan_entry.big_plan is not None
    assert plan_entry.big_plan.ref_id == big_plan.ref_id


async def test_tasks_are_found_by_who_made_them(world: World) -> None:
    """The user, or a source that generates them; never both at once."""
    todo = await a_todo_task(world)
    chore = await a_chore_task(world)

    user = _ids(await _find(world, just_user=True))
    generated = _ids(await _find(world, just_generated=True))

    assert todo.ref_id in user
    assert chore.ref_id not in user
    assert chore.ref_id in generated
    assert todo.ref_id not in generated
    with pytest.raises(InputValidationError, match="both user tasks and generated"):
        await _find(world, just_user=True, just_generated=True)


async def test_tasks_are_found_by_kind_id_and_status(world: World) -> None:
    """And archived ones only when asked for."""
    todo = await a_todo_task(world)
    chore = await a_chore_task(world)
    done = await a_chore_task(world)
    await _mark_done(world, done)
    archived = await a_chore_task(world)
    await world.execute(
        InboxTaskArchiveUseCase, InboxTaskArchiveArgs(ref_id=archived.ref_id)
    )

    assert _ids(await _find(world, namespaces=[TODO_TASK])) == {todo.ref_id}
    assert _ids(await _find(world, namespaces=[CHORE])) == {chore.ref_id, done.ref_id}
    assert _ids(await _find(world, namespaces=[CHORE], just_workable=True)) == {
        chore.ref_id
    }
    assert _ids(await _find(world, namespaces=[CHORE], allow_archived=True)) == {
        chore.ref_id,
        done.ref_id,
        archived.ref_id,
    }
    assert _ids(await _find(world, ref_ids=[chore.ref_id])) == {chore.ref_id}


async def test_kinds_of_tasks_need_their_features_on(world: World) -> None:
    """Asking for one that is off is refused."""
    await world.set_workspace_feature(WorkspaceFeature.BIG_PLANS, False)

    with pytest.raises(UnavailableForContextError, match=BIG_PLAN):
        await _find(world, namespaces=[BIG_PLAN])


async def test_tasks_are_found_by_the_entity_they_are_for(world: World) -> None:
    """Through the access the user has to that entity."""
    first = await a_todo_task(world)
    await a_todo_task(world, "Other")

    result = await _find(world, source_ref_ids=[first.owner.ref_id])

    assert _ids(result) == {first.ref_id}


async def test_another_user_does_not_find_my_tasks(world: World) -> None:
    """They find the ones in their own workspace."""
    mine = await a_todo_task(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    theirs = await a_todo_task(world, "Bob's", as_user=bob)

    found = _ids(await _find(world, as_user=bob))

    assert theirs.ref_id in found
    assert mine.ref_id not in found


async def test_the_tasks_of_email_and_slack_tasks_come_with_them(
    world: World,
) -> None:
    """And are found by their kind."""
    await with_push_integrations(world)
    email = await an_email_task(world)
    slack = await a_slack_task(world)
    [email_task] = await inbox_tasks_of(world, email)
    [slack_task] = await inbox_tasks_of(world, slack)

    result = await _find(world, namespaces=[EMAIL_TASK, SLACK_TASK])

    assert _ids(result) == {email_task.ref_id, slack_task.ref_id}
    entries = {entry.inbox_task.ref_id: entry for entry in result.entries}
    assert entries[email_task.ref_id].email_task is not None
    assert entries[email_task.ref_id].email_task.ref_id == email.ref_id  # type: ignore[union-attr]
    assert entries[email_task.ref_id].slack_task is None
    assert entries[slack_task.ref_id].slack_task is not None
    assert entries[slack_task.ref_id].slack_task.ref_id == slack.ref_id  # type: ignore[union-attr]
    assert entries[slack_task.ref_id].email_task is None
    # Generated, yet the user may edit them as their own, so they are found
    # with the user's tasks too.
    both = {email_task.ref_id, slack_task.ref_id}
    assert both <= _ids(await _find(world, just_generated=True))
    assert both <= _ids(await _find(world, just_user=True))


async def test_the_tasks_of_email_and_slack_tasks_need_them_on(world: World) -> None:
    """Which they are not, out of the box."""
    with pytest.raises(UnavailableForContextError, match=EMAIL_TASK):
        await _find(world, namespaces=[EMAIL_TASK])
    with pytest.raises(UnavailableForContextError, match=SLACK_TASK):
        await _find(world, namespaces=[SLACK_TASK])


async def test_the_task_of_an_archived_person_comes_with_their_contact(
    world: World,
) -> None:
    """When archived tasks are asked for."""
    person = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    await regen(world, person)
    [task] = await tasks_of(world, person_link(person))
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=person.ref_id))

    result = await _find(world, allow_archived=True, ref_ids=[task.ref_id])

    [entry] = result.entries
    assert entry.person is not None
    assert entry.person.ref_id == person.ref_id
    assert entry.contact is not None
