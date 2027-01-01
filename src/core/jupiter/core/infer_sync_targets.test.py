"""Tests for which sync targets the enabled features allow."""

import dataclasses

import pytest
from jupiter.core.features import (
    FeatureControl,
    UserFeature,
    WorkspaceFeature,
    WorkspaceFeatureFlagsControls,
)
from jupiter.core.infer_sync_targets import infer_sync_targets_for_enabled_features
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import Workspace

_ALL_USER_CONTROLLED = WorkspaceFeatureFlagsControls(
    {feature: FeatureControl.USER for feature in WorkspaceFeature}
)

_NEEDS: dict[SyncTarget, WorkspaceFeature | UserFeature] = {
    SyncTarget.TODO_TASKS: WorkspaceFeature.TODO_TASK,
    SyncTarget.WORKING_MEM: WorkspaceFeature.WORKING_MEM,
    SyncTarget.TIME_PLANS: WorkspaceFeature.TIME_PLANS,
    SyncTarget.SCHEDULES: WorkspaceFeature.SCHEDULE,
    SyncTarget.HABITS: WorkspaceFeature.HABITS,
    SyncTarget.CHORES: WorkspaceFeature.CHORES,
    SyncTarget.BIG_PLANS: WorkspaceFeature.BIG_PLANS,
    SyncTarget.INITIATIVES: WorkspaceFeature.INITIATIVES,
    SyncTarget.JOURNALS: WorkspaceFeature.JOURNALS,
    SyncTarget.DOCS: WorkspaceFeature.DOCS,
    SyncTarget.VACATIONS: WorkspaceFeature.VACATIONS,
    SyncTarget.ASPECTS: WorkspaceFeature.LIFE_PLAN,
    SyncTarget.CHAPTERS: WorkspaceFeature.LIFE_PLAN,
    SyncTarget.GOALS: WorkspaceFeature.LIFE_PLAN,
    SyncTarget.MILESTONES: WorkspaceFeature.LIFE_PLAN,
    SyncTarget.VISIONS: WorkspaceFeature.LIFE_PLAN,
    SyncTarget.LIFE_PLAN_EVAL: WorkspaceFeature.LIFE_PLAN,
    SyncTarget.PERSONS: WorkspaceFeature.PRM,
    SyncTarget.OCCASIONS: WorkspaceFeature.PRM,
    SyncTarget.CIRCLES: WorkspaceFeature.PRM,
    SyncTarget.SMART_LISTS: WorkspaceFeature.SMART_LISTS,
    SyncTarget.METRICS: WorkspaceFeature.METRICS,
    SyncTarget.SLACK_TASKS: WorkspaceFeature.SLACK_TASKS,
    SyncTarget.EMAIL_TASKS: WorkspaceFeature.EMAIL_TASKS,
    SyncTarget.GAMIFICATION: UserFeature.GAMIFICATION,
}


def _user(*features: UserFeature) -> User:
    return dataclasses.replace(
        local_user("1"),
        feature_flags={feature: feature in features for feature in UserFeature},
    )


def _workspace(*features: WorkspaceFeature) -> Workspace:
    return Workspace.new_workspace(
        make_domain_context(),
        WorkspaceName("Work"),
        _ALL_USER_CONTROLLED,
        {feature: True for feature in features},
    )


def _with(feature: WorkspaceFeature | UserFeature) -> tuple[User, Workspace]:
    if isinstance(feature, UserFeature):
        return _user(feature), _workspace()
    return _user(), _workspace(feature)


def test_every_target_is_accounted_for() -> None:
    """Each target needs a feature."""
    assert set(_NEEDS) == set(SyncTarget)


@pytest.mark.parametrize(("target", "feature"), list(_NEEDS.items()))
def test_a_target_is_kept_when_its_feature_is_on(
    target: SyncTarget, feature: WorkspaceFeature | UserFeature
) -> None:
    """And only then."""
    user, workspace = _with(feature)

    assert target in infer_sync_targets_for_enabled_features(user, workspace, [target])
    assert (
        infer_sync_targets_for_enabled_features(_user(), _workspace(), [target]) == []
    )


def test_none_asks_for_every_target_the_features_allow() -> None:
    """In the order of the targets."""
    user = _user(*UserFeature)
    workspace = _workspace(*WorkspaceFeature)

    assert infer_sync_targets_for_enabled_features(user, workspace) == list(SyncTarget)


def test_an_empty_list_asks_for_no_targets() -> None:
    """Not for all of them."""
    user = _user(*UserFeature)
    workspace = _workspace(*WorkspaceFeature)

    assert infer_sync_targets_for_enabled_features(user, workspace, []) == []


def test_the_targets_asked_for_keep_their_order() -> None:
    """And those the features forbid are dropped."""
    user = _user()
    workspace = _workspace(WorkspaceFeature.HABITS, WorkspaceFeature.CHORES)

    assert infer_sync_targets_for_enabled_features(
        user,
        workspace,
        [SyncTarget.CHORES, SyncTarget.METRICS, SyncTarget.HABITS],
    ) == [SyncTarget.CHORES, SyncTarget.HABITS]


def test_goals_come_with_the_life_plan() -> None:
    """Like the rest of the life plan."""
    workspace = _workspace(WorkspaceFeature.LIFE_PLAN)

    assert infer_sync_targets_for_enabled_features(
        _user(), workspace, [SyncTarget.GOALS]
    ) == [SyncTarget.GOALS]
