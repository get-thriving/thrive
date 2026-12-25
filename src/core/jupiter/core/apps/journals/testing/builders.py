"""Builders for journals and their questions, in a `World`."""

from typing import Any

from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.journals.root import Journal
from jupiter.core.apps.journals.sub.question.root import JournalQuestion
from jupiter.core.apps.journals.sub.question.use_case.create import (
    JournalQuestionCreateArgs,
    JournalQuestionCreateUseCase,
)
from jupiter.core.apps.journals.use_case.create import (
    JournalCreateArgs,
    JournalCreateResult,
    JournalCreateUseCase,
)
from jupiter.core.apps.journals.use_case.regen import (
    JournalRegenArgs,
    JournalRegenUseCase,
)
from jupiter.core.apps.journals.use_case.update_settings import (
    JournalUpdateSettingsArgs,
    JournalUpdateSettingsUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


async def a_journal_written(
    world: World,
    right_now: str = "2026-06-15",
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> JournalCreateResult:
    """A journal a user starts by hand, and its note."""
    fields: dict[str, Any] = {
        "right_now": ADate.from_str(right_now),
        "period": period,
        "question_ref_ids": None,
    }
    fields.update(overrides)
    return await world.execute(
        JournalCreateUseCase, JournalCreateArgs(**fields), as_user=as_user
    )


async def a_journal(
    world: World,
    right_now: str = "2026-06-15",
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> Journal:
    """A journal a user starts by hand."""
    result = await a_journal_written(
        world, right_now, period, as_user=as_user, **overrides
    )
    return result.new_journal


def journal_link(journal: Journal) -> EntityLink:
    """The link to a journal, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.JOURNAL.value, journal.ref_id)


async def a_question(
    world: World,
    name: str = "What went well?",
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    *,
    as_user: EntityId | None = None,
) -> JournalQuestion:
    """A standard question for the journals of a period."""
    result = await world.execute(
        JournalQuestionCreateUseCase,
        JournalQuestionCreateArgs(name=EntityName(name), period=period),
        as_user=as_user,
    )
    return result.new_journal_question


async def generated_journals(
    world: World, *, as_user: EntityId | None = None
) -> list[Journal]:
    """Let journals be generated, as a new workspace's settings say, and find them.

    A new workspace has weekly journals with a writing task, three days ahead.
    """
    await world.execute(JournalRegenUseCase, JournalRegenArgs(), as_user=as_user)
    return await journals_of(world)


async def journals_of(
    world: World, workspace_ref_id: EntityId | None = None
) -> list[Journal]:
    """The journals of a workspace, archived ones too."""
    async with world.uow() as uow:
        collection = await uow.get_for(JournalCollection).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )
        return await uow.get_for(Journal).find_all(
            collection.ref_id, allow_archived=True
        )


async def writing_tasks_of(world: World, journal: Journal) -> list[InboxTask]:
    """The writing tasks of a journal, archived ones too."""
    async with world.uow() as uow:
        return await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            owner=journal_link(journal), allow_archived=True
        )


async def the_journal_collection(
    world: World, workspace_ref_id: EntityId | None = None
) -> JournalCollection:
    """The journal settings of a workspace."""
    async with world.uow() as uow:
        return await uow.get_for(JournalCollection).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )


async def load_journal(world: World, journal: Journal) -> Journal:
    """A journal as it is stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(Journal).load_by_id(
            journal.ref_id, allow_archived=True
        )


def settings_args(**changes: Any) -> JournalUpdateSettingsArgs:
    """Journal settings changing only what is given."""
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in (
            "periods",
            "generation_approach",
            "generation_in_advance_days",
            "writing_task_eisen",
            "writing_task_difficulty",
            "include_aspects_in_note",
            "include_goals_in_note",
            "schedulability",
            "scheduling_event_duration_mins",
            "scheduling_event_count",
        )
    }
    return JournalUpdateSettingsArgs(**actions)


async def change_settings(
    world: World, *, as_user: EntityId | None = None, **changes: Any
) -> None:
    """Change the journal settings of a workspace."""
    await world.execute(
        JournalUpdateSettingsUseCase, settings_args(**changes), as_user=as_user
    )
