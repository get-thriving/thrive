"""Builders for todo tasks, in a `World`."""

from typing import Any

from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.use_case.associate_with_todo_tasks import (
    TimePlanAssociateWithTodoTasksArgs,
    TimePlanAssociateWithTodoTasksUseCase,
)
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.use_case.create import (
    TodoTaskCreateArgs,
    TodoTaskCreateResult,
    TodoTaskCreateUseCase,
)
from jupiter.core.apps.todo.use_case.update import TodoTaskUpdateArgs
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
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


async def plan_todos(
    world: World,
    time_plan_ref_id: EntityId,
    *todo_tasks: TodoTask,
    as_user: EntityId | None = None,
) -> None:
    """Put todo tasks in a time plan, as things to finish."""
    await world.execute(
        TimePlanAssociateWithTodoTasksUseCase,
        TimePlanAssociateWithTodoTasksArgs(
            ref_id=time_plan_ref_id,
            todo_task_ref_ids=[t.ref_id for t in todo_tasks],
            override_existing_dates=False,
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )
