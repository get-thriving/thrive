"""Tests for the workspace, its settings and what its features turn on."""

import pytest
from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES,
    BIG_PLAN,
    CHORE,
    EMAIL_TASK,
    HABIT,
    JOURNAL,
    LIFE_PLAN_EVAL,
    METRIC,
    PERSON_CATCH_UP,
    PERSON_OCCASION,
    SLACK_TASK,
    TIME_PLAN,
    TODO_TASK,
    WORKING_MEM_CLEANUP,
)
from jupiter.core.features import (
    HOSTED_GLOBAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
    FeatureControl,
    WorkspaceFeature,
    WorkspaceFeatureFlagsControls,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.errors import InputValidationError
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction

_ALL_USER_CONTROLLED = WorkspaceFeatureFlagsControls(
    {feature: FeatureControl.USER for feature in WorkspaceFeature}
)

# What each feature turns on, in tags and in inbox task sources. Kept by hand, so
# that a feature that grows a tag has to be thought about here.
_TAGS = {
    WorkspaceFeature.TODO_TASK: {NamedEntityTag.TODO_TASK},
    WorkspaceFeature.WORKING_MEM: {NamedEntityTag.WORKING_MEM},
    WorkspaceFeature.TIME_PLANS: {
        NamedEntityTag.TIME_PLAN,
        NamedEntityTag.TIME_PLAN_ACTIVITY,
    },
    WorkspaceFeature.SCHEDULE: {
        NamedEntityTag.SCHEDULE_STREAM,
        NamedEntityTag.SCHEDULE_EXPORT,
        NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
        NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK,
    },
    WorkspaceFeature.HABITS: {NamedEntityTag.HABIT, NamedEntityTag.HABIT_STACK},
    WorkspaceFeature.CHORES: {NamedEntityTag.CHORE, NamedEntityTag.CHORE_STACK},
    WorkspaceFeature.BIG_PLANS: {
        NamedEntityTag.BIG_PLAN,
        NamedEntityTag.BIG_PLAN_MILESTONE,
    },
    WorkspaceFeature.INITIATIVES: {NamedEntityTag.INITIATIVE},
    WorkspaceFeature.JOURNALS: {NamedEntityTag.JOURNAL},
    WorkspaceFeature.DOCS: {NamedEntityTag.DOC},
    WorkspaceFeature.VACATIONS: {NamedEntityTag.VACATION, NamedEntityTag.TRAVEL_WISH},
    WorkspaceFeature.LIFE_PLAN: {
        NamedEntityTag.ASPECT,
        NamedEntityTag.CHAPTER,
        NamedEntityTag.GOAL,
        NamedEntityTag.VISION,
    },
    WorkspaceFeature.SMART_LISTS: {
        NamedEntityTag.SMART_LIST,
        NamedEntityTag.SMART_LIST_ITEM,
    },
    WorkspaceFeature.METRICS: {NamedEntityTag.METRIC, NamedEntityTag.METRIC_ENTRY},
    WorkspaceFeature.PRM: {NamedEntityTag.PERSON, NamedEntityTag.CIRCLE},
    WorkspaceFeature.SLACK_TASKS: {NamedEntityTag.SLACK_TASK},
    WorkspaceFeature.EMAIL_TASKS: {NamedEntityTag.EMAIL_TASK},
}

_SOURCES = {
    WorkspaceFeature.TODO_TASK: set[str](),
    WorkspaceFeature.WORKING_MEM: {WORKING_MEM_CLEANUP},
    WorkspaceFeature.TIME_PLANS: {TIME_PLAN},
    WorkspaceFeature.SCHEDULE: set[str](),
    WorkspaceFeature.HABITS: {HABIT},
    WorkspaceFeature.CHORES: {CHORE},
    WorkspaceFeature.BIG_PLANS: {BIG_PLAN},
    WorkspaceFeature.INITIATIVES: set[str](),
    WorkspaceFeature.JOURNALS: {JOURNAL},
    WorkspaceFeature.DOCS: set[str](),
    WorkspaceFeature.VACATIONS: set[str](),
    WorkspaceFeature.LIFE_PLAN: {LIFE_PLAN_EVAL},
    WorkspaceFeature.SMART_LISTS: set[str](),
    WorkspaceFeature.METRICS: {METRIC},
    WorkspaceFeature.PRM: {PERSON_OCCASION, PERSON_CATCH_UP},
    WorkspaceFeature.SLACK_TASKS: {SLACK_TASK},
    WorkspaceFeature.EMAIL_TASKS: {EMAIL_TASK},
}


def _workspace(*features: WorkspaceFeature) -> Workspace:
    return Workspace.new_workspace(
        make_domain_context(),
        WorkspaceName("Work"),
        _ALL_USER_CONTROLLED,
        {feature: True for feature in features},
    )


def test_a_new_workspace_completes_its_flags_from_the_controls() -> None:
    """What is not asked for takes the control's standard."""
    workspace = Workspace.new_workspace(
        make_domain_context(),
        WorkspaceName("Work"),
        WorkspaceFeatureFlagsControls(
            {
                **_ALL_USER_CONTROLLED.controls,
                WorkspaceFeature.DOCS: FeatureControl.ALWAYS_ON,
            }
        ),
        {WorkspaceFeature.HABITS: True},
    )

    assert str(workspace.name) == "Work"
    assert workspace.created_time == DEFAULT_TEST_TIME
    assert {f for f, on in workspace.feature_flags.items() if on} == {
        WorkspaceFeature.HABITS,
        WorkspaceFeature.DOCS,
    }
    assert set(workspace.feature_flags) == set(WorkspaceFeature)


def test_a_new_workspace_cannot_turn_on_what_the_hosting_keeps_off() -> None:
    """Slack tasks are off in a hosted instance, whatever is asked."""
    with pytest.raises(InputValidationError, match="slack-tasks"):
        Workspace.new_workspace(
            make_domain_context(),
            WorkspaceName("Work"),
            HOSTED_GLOBAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
            {WorkspaceFeature.SLACK_TASKS: True},
        )


def test_update_changes_the_name_only_when_asked() -> None:
    """A do-nothing update keeps the name."""
    workspace = _workspace()
    later = make_domain_context(DEFAULT_TEST_TIME.add_minutes(5))

    kept = workspace.update(later, name=UpdateAction.do_nothing())
    renamed = workspace.update(
        later, name=UpdateAction.change_to(WorkspaceName("Home"))
    )

    assert str(kept.name) == "Work"
    assert str(renamed.name) == "Home"
    assert renamed.last_modified_time == later.action_timestamp


def test_changing_flags_keeps_what_is_not_mentioned() -> None:
    """The new flags apply over the old ones."""
    workspace = _workspace(WorkspaceFeature.HABITS, WorkspaceFeature.DOCS)

    changed = workspace.change_feature_flags(
        make_domain_context(),
        _ALL_USER_CONTROLLED,
        {WorkspaceFeature.HABITS: False, WorkspaceFeature.CHORES: True},
    )

    assert changed.is_feature_available(WorkspaceFeature.CHORES)
    assert changed.is_feature_available(WorkspaceFeature.DOCS)
    assert not changed.is_feature_available(WorkspaceFeature.HABITS)


def test_every_feature_is_mapped_here() -> None:
    """A new feature needs a row in the tables above."""
    assert set(_TAGS) == set(WorkspaceFeature)
    assert set(_SOURCES) == set(WorkspaceFeature)


@pytest.mark.parametrize("feature", list(WorkspaceFeature))
def test_a_feature_turns_on_its_tags(feature: WorkspaceFeature) -> None:
    """With one feature on, its tags and no others are kept."""
    tags = _workspace(feature).infer_entity_tags_for_enabled_features()

    assert set(tags) == _TAGS[feature]


def test_no_feature_keeps_no_tags() -> None:
    """Everything off, nothing on."""
    assert _workspace().infer_entity_tags_for_enabled_features() == []


def test_tags_are_filtered_to_those_asked_for_in_order() -> None:
    """Only the asked-for tags whose feature is on, as they were asked."""
    workspace = _workspace(WorkspaceFeature.HABITS, WorkspaceFeature.CHORES)

    tags = workspace.infer_entity_tags_for_enabled_features(
        [NamedEntityTag.CHORE, NamedEntityTag.METRIC, NamedEntityTag.HABIT]
    )

    assert tags == [NamedEntityTag.CHORE, NamedEntityTag.HABIT]


@pytest.mark.parametrize("feature", list(WorkspaceFeature))
def test_a_feature_turns_on_its_sources(feature: WorkspaceFeature) -> None:
    """With one feature on, its sources are kept, beside todo tasks which always are."""
    sources = _workspace(feature).infer_sources_for_enabled_features()

    assert set(sources) == {TODO_TASK} | _SOURCES[feature]


def test_every_source_has_a_feature_or_is_always_on() -> None:
    """With everything on, every source is kept."""
    sources = _workspace(*WorkspaceFeature).infer_sources_for_enabled_features()

    assert sources == list(ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES)


def test_sources_are_filtered_to_those_asked_for() -> None:
    """Only the asked-for sources whose feature is on."""
    workspace = _workspace(WorkspaceFeature.HABITS)

    sources = workspace.infer_sources_for_enabled_features([HABIT, CHORE, TODO_TASK])

    assert sources == [HABIT, TODO_TASK]
