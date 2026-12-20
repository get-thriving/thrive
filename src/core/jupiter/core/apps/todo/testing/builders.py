"""Builders for todo tasks, in a `World`."""

from typing import Any

from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.use_case.create import (
    TodoTaskCreateArgs,
    TodoTaskCreateResult,
    TodoTaskCreateUseCase,
)
from jupiter.core.apps.todo.use_case.update import TodoTaskUpdateArgs
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.testing.builders import create_note
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.update_action import UpdateAction


def todo_create_args(name: str = "Buy milk", **overrides: Any) -> TodoTaskCreateArgs:
    """The args for a todo task in the root aspect, with nothing else set."""
    fields: dict[str, Any] = {
        "name": InboxTaskName(name),
        "aspect_ref_id": None,
        "chapter_ref_id": None,
        "goal_ref_id": None,
        "time_plan_ref_id": None,
        "time_plan_activity_kind": None,
        "time_plan_activity_feasability": None,
        "is_key": False,
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
        "actionable_date": None,
        "due_date": None,
        "schedulability": None,
        "scheduling_event_duration_mins": None,
        "scheduling_event_count": None,
    }
    fields.update(overrides)
    return TodoTaskCreateArgs(**fields)


def todo_update_args(ref_id: EntityId, **changes: Any) -> TodoTaskUpdateArgs:
    """The args for updating a todo task that change only what is given."""
    fields: dict[str, Any] = {
        name: UpdateAction.do_nothing()
        for name in (
            "name",
            "status",
            "aspect_ref_id",
            "chapter_ref_id",
            "goal_ref_id",
            "is_key",
            "eisen",
            "difficulty",
            "actionable_date",
            "due_date",
            "schedulability",
            "scheduling_event_duration_mins",
            "scheduling_event_count",
        )
    }
    fields.update(
        {name: UpdateAction.change_to(value) for name, value in changes.items()}
    )
    return TodoTaskUpdateArgs(ref_id=ref_id, **fields)


async def a_todo(
    world: World,
    name: str = "Buy milk",
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> TodoTaskCreateResult:
    """A new todo task and its inbox task, made the way the WebUI makes them."""
    return await world.execute(
        TodoTaskCreateUseCase, todo_create_args(name, **overrides), as_user=as_user
    )


def todo_link(todo_task: TodoTask) -> EntityLink:
    """The link to a todo task, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.TODO_TASK.value, todo_task.ref_id)


async def inbox_tasks_of(world: World, todo_task: TodoTask) -> list[InboxTask]:
    """The inbox tasks of a todo task, archived ones too."""
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=todo_link(todo_task)
        )


async def dress_up(
    world: World, todo_task: TodoTask, *, as_user: EntityId | None = None
) -> None:
    """Hang a tag, a contact, a location and a note off a todo task."""
    owner = todo_link(todo_task)
    await world.execute(
        TagLinkUpsertUseCase,
        TagLinkUpsertArgs(owner=owner, tag_names={TagName("home")}),
        as_user=as_user,
    )
    await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=owner, contact_names={ContactName("Grace")}),
        as_user=as_user,
    )
    location = await create_location(world, as_user=as_user)
    await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=owner, locations_ref_ids=[location.ref_id]),
        as_user=as_user,
    )
    await create_note(world, owner, as_user=as_user)


async def what_hangs_off(world: World, todo_task: TodoTask) -> dict[str, list[bool]]:
    """Whether each thing a todo task owns is archived, by kind, removed ones left out."""
    owner = todo_link(todo_task)
    async with world.uow() as uow:
        return {
            "inbox_tasks": [
                it.archived
                for it in await uow.get_for(InboxTask).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "notes": [
                it.archived
                for it in await uow.get_for(Note).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "tag_links": [
                it.archived
                for it in await uow.get_for(TagLink).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "contact_links": [
                it.archived
                for it in await uow.get_for(ContactLink).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "location_links": [
                it.archived
                for it in await uow.get_for(LocationLink).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
        }
