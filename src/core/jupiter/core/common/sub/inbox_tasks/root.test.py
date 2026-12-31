"""Tests for an inbox task."""

from collections.abc import Callable
from typing import Any

import pytest
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.shareable import ALLOWED_SHARED_ACCESS_OWNER_TYPES
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import (
    ALLOWED_INBOX_TASK_OWNER_TYPES,
    OCCASION_TASK_DIFFICULTY,
    SHAREABLE_INBOX_TASK_OWNER_TYPES,
    WORKING_MEM_CLEANUP_TASK_DIFFICULTY,
    CannotModifyGeneratedTaskError,
    InboxTask,
)
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.timezone import UTC
from jupiter.core.push_integrations.extra_info import PushGenerationExtraInfo
from jupiter.core.push_integrations.sub.email.user_name import EmailUserName
from jupiter.core.push_integrations.sub.slack.channel_name import SlackChannelName
from jupiter.core.push_integrations.sub.slack.user_name import SlackUserName
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_COLLECTION = EntityId("1")
_OWNER = EntityId("7")
_JUL_1 = ADate.from_str("2026-07-01")
_JUL_10 = ADate.from_str("2026-07-10")
_GEN = Timestamp.from_components(2026, 6, 1, 0, 0)
_LATER = Timestamp.from_components(2026, 6, 20, 9, 0)


def _ctx(at: Timestamp | None = None) -> DomainContext:
    return make_domain_context(at) if at else make_domain_context()


def _todo(status: InboxTaskStatus = InboxTaskStatus.NOT_STARTED) -> InboxTask:
    return InboxTask.new_inbox_task_for_todo(
        _ctx(),
        inbox_task_collection_ref_id=_COLLECTION,
        todo_ref_id=_OWNER,
        name=InboxTaskName("Buy milk"),
        status=status,
        is_key=False,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=_JUL_1,
        due_date=_JUL_10,
    )


def _chore() -> InboxTask:
    return InboxTask.new_inbox_task_for_chore(
        _ctx(),
        inbox_task_collection_ref_id=_COLLECTION,
        name=InboxTaskName("Dishes"),
        is_key=True,
        eisen=Eisen.URGENT,
        difficulty=Difficulty.MEDIUM,
        actionable_date=None,
        due_date=_JUL_10,
        chore_ref_id=_OWNER,
        recurring_task_timeline="2026,Q3,Jul,W27,Jul10",
        recurring_task_gen_right_now=_GEN,
    )


def _big_plan(
    actionable_date: ADate | None = None, due_date: ADate | None = None
) -> InboxTask:
    return InboxTask.new_inbox_task_for_big_plan(
        _ctx(),
        inbox_task_collection_ref_id=_COLLECTION,
        name=InboxTaskName("Book flights"),
        status=InboxTaskStatus.NOT_STARTED,
        is_key=False,
        eisen=Eisen.IMPORTANT,
        difficulty=Difficulty.HARD,
        actionable_date=actionable_date,
        due_date=due_date,
        big_plan_ref_id=_OWNER,
        big_plan_actionable_date=_JUL_1,
        big_plan_due_date=_JUL_10,
    )


def _extra_info(name: str | None = None) -> PushGenerationExtraInfo:
    return PushGenerationExtraInfo(
        timezone=UTC,
        name=InboxTaskName(name) if name else None,
        status=None,
        eisen=Eisen.URGENT,
        difficulty=Difficulty.MEDIUM,
        actionable_date=_JUL_1,
        due_date=_JUL_10,
    )


def _slack(channel: str | None = "general", name: str | None = None) -> InboxTask:
    return InboxTask.new_inbox_task_for_slack_task(
        _ctx(),
        inbox_task_collection_ref_id=_COLLECTION,
        slack_task_ref_id=_OWNER,
        user=SlackUserName("ann"),
        channel=SlackChannelName(channel) if channel else None,
        message="Can you look?",
        generation_extra_info=_extra_info(name),
    )


def _email(name: str | None = None) -> InboxTask:
    return InboxTask.new_inbox_task_for_email_task(
        _ctx(),
        inbox_task_collection_ref_id=_COLLECTION,
        email_task_ref_id=_OWNER,
        from_address=EmailAddress("ann@example.com"),
        from_name=EmailUserName("Ann"),
        to_address=EmailAddress("me@example.com"),
        subject="Hi",
        body="Can you look?",
        generation_extra_info=_extra_info(name),
    )


def _occasion(kind: OccasionKind) -> InboxTask:
    return InboxTask.new_inbox_task_for_person_occasion(
        _ctx(),
        inbox_task_collection_ref_id=_COLLECTION,
        name=InboxTaskName("Birthday"),
        due_date=_JUL_10,
        occasion_kind=kind,
        occasion_person_name=ContactName("Bob"),
        occasion_ref_id=_OWNER,
        recurring_task_timeline="2026",
        recurring_task_gen_right_now=_GEN,
        preparation_days_cnt=3,
    )


def _habit(repeat_index: int, repeats: int | None) -> InboxTask:
    return InboxTask.new_inbox_task_for_habit(
        _ctx(),
        inbox_task_collection_ref_id=_COLLECTION,
        name=InboxTaskName("Run"),
        is_key=False,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=None,
        due_date=_JUL_10,
        habit_ref_id=_OWNER,
        recurring_task_timeline="2026,Q3,Jul,W27",
        recurring_task_repeat_index=repeat_index,
        recurring_task_gen_right_now=_GEN,
        repeats_in_period_count=repeats,
    )


def _recurring(kind: str) -> InboxTask:
    common: dict[str, Any] = {
        "inbox_task_collection_ref_id": _COLLECTION,
        "name": InboxTaskName("Thing"),
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
        "actionable_date": None,
        "due_date": _JUL_10,
        "recurring_task_timeline": "2026,Q3",
        "recurring_task_gen_right_now": _GEN,
    }
    makers: dict[str, Callable[..., InboxTask]] = {
        "TimePlan": lambda: InboxTask.new_inbox_task_for_time_plan(
            _ctx(), time_plan_ref_id=_OWNER, **common
        ),
        "Journal": lambda: InboxTask.new_inbox_task_for_journal(
            _ctx(), journal_ref_id=_OWNER, **common
        ),
        "Metric": lambda: InboxTask.new_inbox_task_for_metric_collection(
            _ctx(), metric_ref_id=_OWNER, **common
        ),
        "Person": lambda: InboxTask.new_inbox_task_for_person_catch_up(
            _ctx(), person_ref_id=_OWNER, **common
        ),
        "LifePlan": lambda: InboxTask.new_inbox_task_for_life_plan_eval(
            _ctx(), life_plan_ref_id=_OWNER, **common
        ),
        "WorkingMemCollection": lambda: InboxTask.new_inbox_task_for_working_mem_cleanup(
            _ctx(),
            inbox_task_collection_ref_id=_COLLECTION,
            name=InboxTaskName("Thing"),
            due_date=_JUL_10,
            working_mem_collection_ref_id=_OWNER,
            recurring_task_timeline="2026,Q3",
            recurring_task_gen_right_now=_GEN,
        ),
    }
    return makers[kind]()


def test_a_todo_task_is_made_with_the_given_fields() -> None:
    """Owned by its todo, with no recurrence."""
    task = _todo()

    assert task.owner.the_type == "TodoTask"
    assert task.owner.ref_id == _OWNER
    assert task.inbox_task_collection.ref_id == _COLLECTION
    assert task.name == InboxTaskName("Buy milk")
    assert (task.actionable_date, task.due_date) == (_JUL_1, _JUL_10)
    assert task.recurring_timeline is None
    assert task.working_time is None
    assert task.completed_time is None


@pytest.mark.parametrize(
    ("status", "working", "completed"),
    [
        (InboxTaskStatus.NOT_STARTED, False, False),
        (InboxTaskStatus.IN_PROGRESS, True, False),
        (InboxTaskStatus.DONE, True, True),
    ],
)
def test_a_task_made_in_progress_or_done_is_stamped_so(
    status: InboxTaskStatus, working: bool, completed: bool
) -> None:
    """With the time it was made at."""
    task = _todo(status)

    assert (task.working_time is not None) is working
    assert (task.completed_time is not None) is completed
    assert task.is_working_or_more is working
    assert task.is_completed is completed
    assert task.is_working is (status is InboxTaskStatus.IN_PROGRESS)


def test_a_task_cannot_be_actionable_after_it_is_due() -> None:
    """When it has both dates."""
    with pytest.raises(InputValidationError, match="should be before the due date"):
        InboxTask.new_inbox_task_for_todo(
            _ctx(),
            inbox_task_collection_ref_id=_COLLECTION,
            todo_ref_id=_OWNER,
            name=InboxTaskName("Late"),
            status=InboxTaskStatus.NOT_STARTED,
            is_key=False,
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            actionable_date=_JUL_10,
            due_date=_JUL_1,
        )


def test_a_big_plan_task_takes_the_plans_dates_when_it_has_none() -> None:
    """Its own win when it has them."""
    defaulted = _big_plan()
    own = _big_plan(actionable_date=_JUL_1, due_date=ADate.from_str("2026-07-05"))

    assert (defaulted.actionable_date, defaulted.due_date) == (_JUL_1, _JUL_10)
    assert own.due_date == ADate.from_str("2026-07-05")


def test_a_chore_task_records_its_recurrence() -> None:
    """And starts not started."""
    task = _chore()

    assert task.owner.the_type == "Chore"
    assert task.status is InboxTaskStatus.NOT_STARTED
    assert task.recurring_timeline == "2026,Q3,Jul,W27,Jul10"
    assert task.recurring_gen_right_now == _GEN
    assert task.recurring_repeat_index is None
    assert task.is_key


@pytest.mark.parametrize(
    ("kind", "name"),
    [
        ("TimePlan", "Thing"),
        ("Journal", "Thing"),
        ("Metric", "Collect value for metric Thing"),
        ("Person", "Catch up with Thing"),
        ("LifePlan", "Thing"),
        ("WorkingMemCollection", "Thing"),
    ],
)
def test_a_recurring_task_is_owned_and_named_for_its_source(
    kind: str, name: str
) -> None:
    """Not started, and with no time of work."""
    task = _recurring(kind)

    assert task.owner.the_type == kind
    assert task.name == InboxTaskName(name)
    assert task.status is InboxTaskStatus.NOT_STARTED
    assert task.recurring_timeline == "2026,Q3"
    assert task.recurring_gen_right_now == _GEN
    assert task.due_date == _JUL_10


def test_a_working_mem_cleanup_task_is_important_and_easy() -> None:
    """It carries no eisen or difficulty of its own."""
    task = _recurring("WorkingMemCollection")

    assert task.eisen is Eisen.IMPORTANT
    assert task.difficulty is WORKING_MEM_CLEANUP_TASK_DIFFICULTY


@pytest.mark.parametrize(
    ("repeat_index", "repeats", "name"),
    [(0, None, "Run"), (0, 1, "Run"), (0, 3, "Run [1]"), (2, 3, "Run [3]")],
)
def test_a_habit_task_is_numbered_when_it_repeats_in_its_period(
    repeat_index: int, repeats: int | None, name: str
) -> None:
    """Counting from one."""
    task = _habit(repeat_index, repeats)

    assert task.name == InboxTaskName(name)
    assert task.recurring_repeat_index == repeat_index


@pytest.mark.parametrize(
    ("kind", "name"),
    [
        (OccasionKind.BIRTHDAY, "Wish Bob's on their Birthday"),
        (OccasionKind.ANNIVERSARY, "Wish Bob's on their anniversary for Birthday"),
        (OccasionKind.HOLIDAY, "Wish Bob's for Birthday holidays"),
        (OccasionKind.OTHER, "Wish Bob's on their Birthday"),
    ],
)
def test_an_occasion_task_is_named_for_the_occasion(
    kind: OccasionKind, name: str
) -> None:
    """And is actionable the preparation days before it."""
    task = _occasion(kind)

    assert task.name == InboxTaskName(name)
    assert task.actionable_date == ADate.from_str("2026-07-07")
    assert task.due_date == _JUL_10
    assert task.eisen is Eisen.IMPORTANT
    assert task.difficulty is OCCASION_TASK_DIFFICULTY


def test_a_slack_task_is_named_and_noted_for_the_message() -> None:
    """In a channel, or in a direct message."""
    in_channel = _slack()
    direct = _slack(channel=None)

    assert in_channel.name == InboxTaskName("Respond to ann on general")
    assert in_channel.notes == (
        "**user**: ann\n**channel**: general\n**message**: Can you look?"
    )
    assert direct.name == InboxTaskName("Respond to ann's DM")
    assert direct.notes is not None
    assert "**channel**: DM" in direct.notes
    assert in_channel.eisen is Eisen.URGENT
    assert (in_channel.actionable_date, in_channel.due_date) == (_JUL_1, _JUL_10)


def test_an_email_task_is_named_and_noted_for_the_email() -> None:
    """From whom, to whom, and what it said."""
    task = _email()

    assert task.name == InboxTaskName(
        "Respond to Ann's <ann@example.com> message sent to me@example.com"
    )
    assert task.notes == (
        "**from**: Ann <ann@example.com>\n**to**: me@example.com\n"
        "**subject**: Hi\n**body**: Can you look?"
    )


def test_a_pushed_task_takes_the_name_it_was_given() -> None:
    """Over the one made up for it."""
    assert _slack(name="Custom").name == InboxTaskName("Custom")
    assert _email(name="Custom").name == InboxTaskName("Custom")


def test_moving_to_working_and_to_done_stamps_the_times() -> None:
    """And moving back clears them."""
    task = _todo()

    working = task.update(
        _ctx(_LATER),
        name=UpdateAction.do_nothing(),
        status=UpdateAction.change_to(InboxTaskStatus.IN_PROGRESS),
        is_key=UpdateAction.do_nothing(),
        actionable_date=UpdateAction.do_nothing(),
        due_date=UpdateAction.do_nothing(),
        eisen=UpdateAction.do_nothing(),
        difficulty=UpdateAction.do_nothing(),
    )
    assert working.working_time == _LATER
    assert working.completed_time is None

    done = _set_status(working, InboxTaskStatus.DONE)
    assert done.working_time == _LATER
    assert done.completed_time == _LATER

    back = _set_status(done, InboxTaskStatus.NOT_STARTED)
    assert back.working_time is None
    assert back.completed_time is None


def _set_status(task: InboxTask, status: InboxTaskStatus) -> InboxTask:
    return task.update(
        _ctx(_LATER),
        name=UpdateAction.do_nothing(),
        status=UpdateAction.change_to(status),
        is_key=UpdateAction.do_nothing(),
        actionable_date=UpdateAction.do_nothing(),
        due_date=UpdateAction.do_nothing(),
        eisen=UpdateAction.do_nothing(),
        difficulty=UpdateAction.do_nothing(),
    )


def test_the_user_changes_the_fields_of_their_own_tasks() -> None:
    """Every one of them."""
    task = _todo().update(
        _ctx(),
        name=UpdateAction.change_to(InboxTaskName("Buy oat milk")),
        status=UpdateAction.do_nothing(),
        is_key=UpdateAction.change_to(True),
        actionable_date=UpdateAction.change_to(None),
        due_date=UpdateAction.change_to(_JUL_1),
        eisen=UpdateAction.change_to(Eisen.URGENT),
        difficulty=UpdateAction.change_to(Difficulty.HARD),
    )

    assert task.name == InboxTaskName("Buy oat milk")
    assert task.is_key
    assert (task.actionable_date, task.due_date) == (None, _JUL_1)
    assert (task.eisen, task.difficulty) == (Eisen.URGENT, Difficulty.HARD)


def test_dates_changed_must_keep_their_order() -> None:
    """Checked against the ones not changed."""
    with pytest.raises(InputValidationError, match="should be before the due date"):
        _todo().update(
            _ctx(),
            name=UpdateAction.do_nothing(),
            status=UpdateAction.do_nothing(),
            is_key=UpdateAction.do_nothing(),
            actionable_date=UpdateAction.do_nothing(),
            due_date=UpdateAction.change_to(ADate.from_str("2026-06-01")),
            eisen=UpdateAction.do_nothing(),
            difficulty=UpdateAction.do_nothing(),
        )


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("name", "name"),
        ("is_key", "is key"),
        ("eisen", "eisen"),
        ("difficulty", "difficulty"),
    ],
)
def test_a_generated_task_keeps_the_fields_of_its_source(
    field: str, message: str
) -> None:
    """Only its status and dates are the user's to change."""
    values: dict[str, Any] = {
        "name": InboxTaskName("Other"),
        "is_key": False,
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
    }
    actions: dict[str, UpdateAction[Any]] = {
        key: UpdateAction.do_nothing() for key in values
    }
    actions[field] = UpdateAction.change_to(values[field])

    with pytest.raises(CannotModifyGeneratedTaskError, match=message) as error:
        _chore().update(
            _ctx(),
            status=UpdateAction.do_nothing(),
            actionable_date=UpdateAction.do_nothing(),
            due_date=UpdateAction.do_nothing(),
            **actions,
        )
    assert error.value.field == message
    # A client's mistake, so the web API answers it with a 422, not a 500.
    assert isinstance(error.value, InputValidationError)

    changed = _chore().update(
        _ctx(),
        name=UpdateAction.do_nothing(),
        status=UpdateAction.change_to(InboxTaskStatus.DONE),
        is_key=UpdateAction.do_nothing(),
        actionable_date=UpdateAction.change_to(_JUL_1),
        due_date=UpdateAction.do_nothing(),
        eisen=UpdateAction.do_nothing(),
        difficulty=UpdateAction.do_nothing(),
    )
    assert changed.status is InboxTaskStatus.DONE
    assert changed.actionable_date == _JUL_1


def test_which_tasks_the_user_may_change_and_remove() -> None:
    """A todo's task goes only with the todo."""
    assert _todo().allow_user_changes
    assert _big_plan().allow_user_changes
    assert _slack().allow_user_changes
    assert not _chore().allow_user_changes
    assert not _todo().can_be_archived_or_removed_independently
    assert _chore().can_be_archived_or_removed_independently


def test_a_time_plan_moves_the_due_date_of_a_users_task() -> None:
    """Dropping an actionable date that would come after it."""
    moved = _todo().change_due_date_via_time_plan(_ctx(), ADate.from_str("2026-07-05"))
    earlier = _todo().change_due_date_via_time_plan(
        _ctx(), ADate.from_str("2026-06-20")
    )

    assert (moved.actionable_date, moved.due_date) == (
        _JUL_1,
        ADate.from_str("2026-07-05"),
    )
    assert (earlier.actionable_date, earlier.due_date) == (
        None,
        ADate.from_str("2026-06-20"),
    )
    with pytest.raises(CannotModifyGeneratedTaskError):
        _chore().change_due_date_via_time_plan(_ctx(), _JUL_1)


def test_a_todo_task_is_relinked_only_to_its_own_todo() -> None:
    """With the fields the todo carries."""
    task = _todo().update_link_to_todo(
        _ctx(_LATER),
        todo_ref_id=_OWNER,
        name=UpdateAction.change_to(InboxTaskName("Renamed")),
        status=UpdateAction.change_to(InboxTaskStatus.DONE),
        is_key=UpdateAction.do_nothing(),
        actionable_date=UpdateAction.do_nothing(),
        due_date=UpdateAction.do_nothing(),
        eisen=UpdateAction.change_to(Eisen.URGENT),
        difficulty=UpdateAction.do_nothing(),
    )
    assert task.name == InboxTaskName("Renamed")
    assert task.completed_time == _LATER
    assert task.eisen is Eisen.URGENT

    no_change = _todo_link(_todo(), _OWNER)
    assert no_change.name == InboxTaskName("Buy milk")
    with pytest.raises(InputValidationError, match="not with the todo task"):
        _todo_link(_todo(), EntityId("8"))
    with pytest.raises(InputValidationError, match="not a user task"):
        _todo_link(_chore(), _OWNER)


def _todo_link(task: InboxTask, todo_ref_id: EntityId) -> InboxTask:
    return task.update_link_to_todo(
        _ctx(),
        todo_ref_id=todo_ref_id,
        name=UpdateAction.do_nothing(),
        status=UpdateAction.do_nothing(),
        is_key=UpdateAction.do_nothing(),
        actionable_date=UpdateAction.do_nothing(),
        due_date=UpdateAction.do_nothing(),
        eisen=UpdateAction.do_nothing(),
        difficulty=UpdateAction.do_nothing(),
    )


def test_a_big_plan_task_is_moved_to_another_big_plan() -> None:
    """But a task of another kind is not."""
    moved = _big_plan().update_link_to_big_plan(
        _ctx(_LATER),
        big_plan_ref_id=EntityId("9"),
        name=UpdateAction.do_nothing(),
        status=UpdateAction.change_to(InboxTaskStatus.BLOCKED),
        is_key=UpdateAction.change_to(True),
        actionable_date=UpdateAction.change_to(None),
        due_date=UpdateAction.do_nothing(),
        eisen=UpdateAction.do_nothing(),
        difficulty=UpdateAction.do_nothing(),
    )

    assert moved.owner.ref_id == EntityId("9")
    assert moved.working_time == _LATER
    assert moved.is_key
    assert moved.actionable_date is None
    with pytest.raises(InputValidationError, match="isn't a big plan one"):
        _chore().update_link_to_big_plan(
            _ctx(),
            big_plan_ref_id=_OWNER,
            name=UpdateAction.do_nothing(),
            status=UpdateAction.do_nothing(),
            is_key=UpdateAction.do_nothing(),
            actionable_date=UpdateAction.do_nothing(),
            due_date=UpdateAction.do_nothing(),
            eisen=UpdateAction.do_nothing(),
            difficulty=UpdateAction.do_nothing(),
        )


def test_a_big_plan_task_moved_without_new_dates_keeps_its_own() -> None:
    """Neither date is checked again when neither changes."""
    task = _big_plan()

    moved = task.update_link_to_big_plan(
        _ctx(_LATER),
        big_plan_ref_id=EntityId("9"),
        name=UpdateAction.do_nothing(),
        status=UpdateAction.do_nothing(),
        is_key=UpdateAction.do_nothing(),
        actionable_date=UpdateAction.do_nothing(),
        due_date=UpdateAction.do_nothing(),
        eisen=UpdateAction.do_nothing(),
        difficulty=UpdateAction.do_nothing(),
    )

    assert moved.owner.ref_id == EntityId("9")
    assert moved.actionable_date == task.actionable_date
    assert moved.due_date == task.due_date


def test_a_generated_task_follows_its_source() -> None:
    """Each kind with the fields its source decides."""
    ctx = _ctx()
    chore = _chore().update_link_to_chore(
        ctx,
        name=InboxTaskName("Pots"),
        timeline="t",
        is_key=False,
        actionable_date=_JUL_1,
        due_date=_JUL_10,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
    )
    assert (chore.name, chore.recurring_timeline, chore.is_key) == (
        InboxTaskName("Pots"),
        "t",
        False,
    )

    habit = _habit(0, None).update_link_to_habit(
        ctx,
        name=InboxTaskName("Swim"),
        timeline="t",
        repeat_index=1,
        repeats_in_period_count=2,
        is_key=True,
        actionable_date=None,
        due_date=_JUL_1,
        eisen=Eisen.URGENT,
        difficulty=Difficulty.HARD,
    )
    assert habit.name == InboxTaskName("Swim [2]")
    assert habit.recurring_repeat_index == 1

    metric = _recurring("Metric").update_link_to_metric(
        ctx,
        name=InboxTaskName("Weight"),
        recurring_timeline="t",
        eisen=Eisen.URGENT,
        difficulty=Difficulty.HARD,
        actionable_date=None,
        due_time=_JUL_1,
    )
    assert metric.name == InboxTaskName("Collect value for metric Weight")
    assert metric.due_date == _JUL_1

    person = _recurring("Person").update_link_to_person_catch_up(
        ctx,
        name=InboxTaskName("Ann"),
        recurring_timeline="t",
        eisen=Eisen.URGENT,
        difficulty=Difficulty.HARD,
        actionable_date=None,
        due_time=_JUL_1,
    )
    assert person.name == InboxTaskName("Catch up with Ann")

    occasion = _occasion(OccasionKind.BIRTHDAY).update_link_to_person_occasion(
        ctx,
        name=InboxTaskName("Birthday"),
        occasion_kind=OccasionKind.HOLIDAY,
        occasion_person_name=ContactName("Ann"),
        recurring_timeline="t",
        preparation_days_cnt=1,
        due_time=_JUL_10,
    )
    assert occasion.name == InboxTaskName("Wish Ann's for Birthday holidays")
    assert occasion.actionable_date == ADate.from_str("2026-07-09")

    cleanup = _recurring("WorkingMemCollection").update_link_to_working_mem_cleanup(
        ctx, name=InboxTaskName("Clean"), due_date=_JUL_1, recurring_timeline="t"
    )
    assert (cleanup.name, cleanup.due_date) == (InboxTaskName("Clean"), _JUL_1)

    for kind, relink in [
        ("TimePlan", InboxTask.update_link_to_time_plan),
        ("Journal", InboxTask.update_link_to_journal),
        ("LifePlan", InboxTask.update_link_to_life_plan_eval),
    ]:
        relinked = relink(
            _recurring(kind),
            ctx,
            eisen=Eisen.URGENT,
            difficulty=Difficulty.HARD,
            due_date=_JUL_1,
        )
        assert (relinked.eisen, relinked.difficulty, relinked.due_date) == (
            Eisen.URGENT,
            Difficulty.HARD,
            _JUL_1,
        )


def test_a_pushed_task_follows_its_message() -> None:
    """Slack or email."""
    slack = _slack().update_link_to_slack_task(
        _ctx(),
        user=SlackUserName("bob"),
        channel=None,
        message="Ping",
        generation_extra_info=_extra_info(),
    )
    assert slack.name == InboxTaskName("Respond to bob's DM")
    assert slack.notes is not None
    assert "Ping" in slack.notes

    email = _email().update_link_to_email_task(
        _ctx(),
        from_address=EmailAddress("bob@example.com"),
        from_name=EmailUserName("Bob"),
        to_address=EmailAddress("me@example.com"),
        subject="Re",
        body="Ping",
        generation_extra_info=_extra_info("Answer Bob"),
    )
    assert email.name == InboxTaskName("Answer Bob")
    assert email.notes is not None
    assert "**subject**: Re" in email.notes


@pytest.mark.parametrize(
    ("relink", "message"),
    [
        (
            lambda t, c: t.update_link_to_working_mem_cleanup(
                c, name=InboxTaskName("x"), due_date=None, recurring_timeline="t"
            ),
            "working memory cleanup",
        ),
        (
            lambda t, c: t.update_link_to_time_plan(
                c, eisen=Eisen.URGENT, difficulty=Difficulty.EASY, due_date=_JUL_1
            ),
            "not a time plan",
        ),
        (
            lambda t, c: t.update_link_to_journal(
                c, eisen=Eisen.URGENT, difficulty=Difficulty.EASY, due_date=_JUL_1
            ),
            "not a journal",
        ),
        (
            lambda t, c: t.update_link_to_life_plan_eval(
                c, eisen=Eisen.URGENT, difficulty=Difficulty.EASY, due_date=_JUL_1
            ),
            "not a life plan eval",
        ),
        (
            lambda t, c: t.update_link_to_habit(
                c,
                name=InboxTaskName("x"),
                timeline="t",
                repeat_index=0,
                repeats_in_period_count=None,
                is_key=False,
                actionable_date=None,
                due_date=_JUL_1,
                eisen=Eisen.URGENT,
                difficulty=Difficulty.EASY,
            ),
            "not a habit",
        ),
        (
            lambda t, c: t.update_link_to_metric(
                c,
                name=InboxTaskName("x"),
                recurring_timeline="t",
                eisen=Eisen.URGENT,
                difficulty=Difficulty.EASY,
                actionable_date=None,
                due_time=_JUL_1,
            ),
            "not for a metric",
        ),
        (
            lambda t, c: t.update_link_to_person_catch_up(
                c,
                name=InboxTaskName("x"),
                recurring_timeline="t",
                eisen=Eisen.URGENT,
                difficulty=Difficulty.EASY,
                actionable_date=None,
                due_time=_JUL_1,
            ),
            "not for a person catch up",
        ),
        (
            lambda t, c: t.update_link_to_person_occasion(
                c,
                name=InboxTaskName("x"),
                occasion_kind=OccasionKind.OTHER,
                occasion_person_name=ContactName("Ann"),
                recurring_timeline="t",
                preparation_days_cnt=0,
                due_time=_JUL_1,
            ),
            "not for a person occasion",
        ),
        (
            lambda t, c: t.update_link_to_slack_task(
                c,
                user=SlackUserName("a"),
                channel=None,
                message="m",
                generation_extra_info=_extra_info(),
            ),
            "not a Slack one",
        ),
        (
            lambda t, c: t.update_link_to_email_task(
                c,
                from_address=EmailAddress("a@example.com"),
                from_name=EmailUserName("A"),
                to_address=EmailAddress("b@example.com"),
                subject="s",
                body="b",
                generation_extra_info=_extra_info(),
            ),
            "not a email one",
        ),
    ],
)
def test_a_task_is_relinked_only_to_its_own_kind_of_source(
    relink: Callable[[InboxTask, DomainContext], InboxTask], message: str
) -> None:
    """A todo's task is never a chore's, say."""
    with pytest.raises(Exception, match=message):
        relink(_todo(), _ctx())


def test_a_chore_task_is_not_relinked_to_a_todo() -> None:
    """Nor the other way around."""
    with pytest.raises(Exception, match="not a chore"):
        _todo().update_link_to_chore(
            _ctx(),
            name=InboxTaskName("x"),
            timeline="t",
            is_key=False,
            actionable_date=None,
            due_date=_JUL_1,
            eisen=Eisen.URGENT,
            difficulty=Difficulty.EASY,
        )


def test_the_shareable_owners_are_the_allowed_ones_that_can_be_shared() -> None:
    """Their intersection."""
    assert SHAREABLE_INBOX_TASK_OWNER_TYPES == (
        ALLOWED_INBOX_TASK_OWNER_TYPES & ALLOWED_SHARED_ACCESS_OWNER_TYPES
    )
    assert "TodoTask" in ALLOWED_INBOX_TASK_OWNER_TYPES
