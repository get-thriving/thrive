"""Tests for a todo task."""

from jupiter.core.apps.todo.name import TodoTaskName
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def a_todo_task() -> TodoTask:
    """A todo task in aspect 7, with no chapter or goal."""
    return TodoTask.new_todo_task(
        make_domain_context(),
        todo_domain_ref_id=EntityId("1"),
        aspect_ref_id=EntityId("7"),
        chapter_ref_id=None,
        goal_ref_id=None,
        name=TodoTaskName("Buy milk"),
        scheduling_params=SchedulingParams.default_for(Difficulty.EASY),
    )


def test_a_new_todo_task_is_what_it_was_made_of() -> None:
    """In its domain, with its name and life plan place."""
    task = a_todo_task()

    assert task.todo_domain.ref_id == EntityId("1")
    assert task.name == TodoTaskName("Buy milk")
    assert task.aspect_ref_id == EntityId("7")
    assert task.chapter_ref_id is None
    assert task.goal_ref_id is None
    assert task.scheduling_params == SchedulingParams.default_for(Difficulty.EASY)


def test_an_update_changes_only_what_it_names() -> None:
    """The rest stays as it was."""
    task = a_todo_task()

    updated = task.update(
        make_domain_context(),
        name=UpdateAction.change_to(TodoTaskName("Buy bread")),
        aspect_ref_id=UpdateAction.do_nothing(),
        chapter_ref_id=UpdateAction.change_to(EntityId("8")),
        goal_ref_id=UpdateAction.do_nothing(),
        scheduling_params=UpdateAction.do_nothing(),
    )

    assert updated.name == TodoTaskName("Buy bread")
    assert updated.chapter_ref_id == EntityId("8")
    assert updated.aspect_ref_id == EntityId("7")
    assert updated.goal_ref_id is None
    assert updated.scheduling_params == task.scheduling_params
    assert updated.version == task.version + 1
