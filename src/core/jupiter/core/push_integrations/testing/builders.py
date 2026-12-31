"""Builders for the email and Slack tasks of a `World`."""

import dataclasses
from typing import Any

from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.use_case.do import GenDoArgs, GenDoUseCase
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.email.use_case.update import EmailTaskUpdateArgs
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.sub.slack.use_case.update import SlackTaskUpdateArgs
from jupiter.core.sync_target import SyncTarget
from jupiter.core.test_helper.use_case.create_email_task_for_test import (
    CreateEmailTaskForTestArgs,
    CreateEmailTaskForTestUseCase,
)
from jupiter.core.test_helper.use_case.create_slack_task_for_test import (
    CreateSlackTaskForTestArgs,
    CreateSlackTaskForTestUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.update_action import UpdateAction


async def with_push_integrations(
    world: World, workspace_ref_id: EntityId | None = None, *, on: bool = True
) -> None:
    """Turn email and Slack tasks on (or off) in a workspace, the world's by default.

    No instance lets a user turn them on, so they are set in storage.
    """
    async with world.uow() as uow:
        workspace = await uow.get_for(Workspace).load_by_id(
            workspace_ref_id or world.workspace_ref_id
        )
        flags = dict(workspace.feature_flags)
        flags[WorkspaceFeature.EMAIL_TASKS] = on
        flags[WorkspaceFeature.SLACK_TASKS] = on
        await uow.get_for(Workspace).save(
            dataclasses.replace(workspace, feature_flags=flags)
        )


async def generate(
    world: World,
    *,
    email_tasks: list[EmailTask] | None = None,
    slack_tasks: list[SlackTask] | None = None,
    as_user: EntityId | None = None,
) -> None:
    """Generate the inbox tasks of email and Slack tasks."""
    await world.execute(
        GenDoUseCase,
        GenDoArgs(
            gen_even_if_not_modified=False,
            today=None,
            gen_targets=[SyncTarget.EMAIL_TASKS, SyncTarget.SLACK_TASKS],
            period=None,
            filter_aspect_ref_ids=None,
            filter_habit_ref_ids=None,
            filter_chore_ref_ids=None,
            filter_metric_ref_ids=None,
            filter_person_ref_ids=None,
            filter_slack_task_ref_ids=(
                [t.ref_id for t in slack_tasks] if slack_tasks is not None else None
            ),
            filter_email_task_ref_ids=(
                [t.ref_id for t in email_tasks] if email_tasks is not None else None
            ),
        ),
        as_user=as_user,
    )


async def an_email_task(
    world: World,
    subject: str = "Lunch on Friday?",
    *,
    generated: bool = True,
    as_user: EntityId | None = None,
) -> EmailTask:
    """An email task, with its inbox task unless told otherwise."""
    result = await world.execute(
        CreateEmailTaskForTestUseCase,
        CreateEmailTaskForTestArgs(subject=subject),
        as_user=as_user,
    )
    if generated:
        await generate(world, email_tasks=[result.new_email_task], as_user=as_user)
    return result.new_email_task


async def a_slack_task(
    world: World,
    message: str = "Can you review the plan?",
    *,
    generated: bool = True,
    as_user: EntityId | None = None,
) -> SlackTask:
    """A Slack task, with its inbox task unless told otherwise."""
    result = await world.execute(
        CreateSlackTaskForTestUseCase,
        CreateSlackTaskForTestArgs(message=message),
        as_user=as_user,
    )
    if generated:
        await generate(world, slack_tasks=[result.new_slack_task], as_user=as_user)
    return result.new_slack_task


async def inbox_tasks_of(world: World, task: EmailTask | SlackTask) -> list[InboxTask]:
    """The inbox tasks made for an email or a Slack task, archived ones too."""
    tag = (
        NamedEntityTag.EMAIL_TASK
        if isinstance(task, EmailTask)
        else NamedEntityTag.SLACK_TASK
    )
    async with world.uow() as uow:
        return await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            allow_archived=True, owner=EntityLink.std(tag.value, task.ref_id)
        )


def _actions(fields: tuple[str, ...], changes: dict[str, Any]) -> dict[str, Any]:
    return {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in fields
    }


_GENERATION_FIELDS = (
    "generation_name",
    "generation_status",
    "generation_eisen",
    "generation_difficulty",
    "generation_actionable_date",
    "generation_due_date",
    "schedulability",
    "scheduling_event_duration_mins",
    "scheduling_event_count",
)


def email_task_update_args(task: EmailTask, **changes: Any) -> EmailTaskUpdateArgs:
    """The args to change an email task, changing only what is given."""
    fields = ("from_address", "from_name", "to_address", "subject", "body")
    return EmailTaskUpdateArgs(
        ref_id=task.ref_id, **_actions(fields + _GENERATION_FIELDS, changes)
    )


def slack_task_update_args(task: SlackTask, **changes: Any) -> SlackTaskUpdateArgs:
    """The args to change a Slack task, changing only what is given."""
    fields = ("user", "channel", "message")
    return SlackTaskUpdateArgs(
        ref_id=task.ref_id, **_actions(fields + _GENERATION_FIELDS, changes)
    )
