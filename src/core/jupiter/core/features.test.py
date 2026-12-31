"""Tests for the features and how much a user controls them."""

import pytest
from jupiter.core.features import (
    BASIC_USER_FEATURE_FLAGS,
    BASIC_USER_FEATURE_FLAGS_ARR,
    BASIC_WORKSPACE_FEATURE_FLAGS,
    BASIC_WORKSPACE_FEATURE_FLAGS_ARR,
    HOSTED_GLOBAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
    LOCAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
    USER_FEATURE_FLAGS_CONTROLS,
    FeatureControl,
    UserFeature,
    UserFeatureFlagsControls,
    WorkspaceFeature,
    WorkspaceFeatureFlagsControls,
)
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize(
    ("control", "standard"),
    [
        (FeatureControl.ALWAYS_ON, True),
        (FeatureControl.ALWAYS_OFF_TECH, False),
        (FeatureControl.ALWAYS_OFF_HOSTING, False),
        (FeatureControl.USER, False),
    ],
)
def test_the_standard_flag_is_on_only_for_always_on(
    control: FeatureControl, standard: bool
) -> None:
    """A feature the user controls starts off."""
    assert control.standard_flag is standard


@pytest.mark.parametrize("value", [True, False])
def test_the_user_can_set_a_feature_either_way(value: bool) -> None:
    """Under their control."""
    assert FeatureControl.USER.check("habits", value) is value


def test_an_always_on_feature_cannot_be_turned_off() -> None:
    """Turning it on is fine."""
    assert FeatureControl.ALWAYS_ON.check("habits", True) is True
    with pytest.raises(InputValidationError, match="Cannot disable habits"):
        FeatureControl.ALWAYS_ON.check("habits", False)


@pytest.mark.parametrize(
    "control", [FeatureControl.ALWAYS_OFF_TECH, FeatureControl.ALWAYS_OFF_HOSTING]
)
def test_an_always_off_feature_cannot_be_turned_on(control: FeatureControl) -> None:
    """Turning it off is fine."""
    assert control.check("slack-tasks", False) is False
    with pytest.raises(InputValidationError, match="Cannot enable slack-tasks"):
        control.check("slack-tasks", True)


def test_user_flags_take_the_change_then_the_current_then_the_standard() -> None:
    """Each feature the controls know of gets a flag."""
    controls = UserFeatureFlagsControls({UserFeature.GAMIFICATION: FeatureControl.USER})

    assert controls.validate_and_complete({UserFeature.GAMIFICATION: True}, {}) == {
        UserFeature.GAMIFICATION: True
    }
    assert controls.validate_and_complete({}, {UserFeature.GAMIFICATION: True}) == {
        UserFeature.GAMIFICATION: True
    }
    assert controls.validate_and_complete({}, {}) == {UserFeature.GAMIFICATION: False}
    assert controls.standard_flag_for(UserFeature.GAMIFICATION) is False


def test_user_flags_are_checked_against_their_controls() -> None:
    """A change the control forbids is refused."""
    controls = UserFeatureFlagsControls(
        {UserFeature.GAMIFICATION: FeatureControl.ALWAYS_ON}
    )

    with pytest.raises(InputValidationError):
        controls.validate_and_complete({UserFeature.GAMIFICATION: False}, {})


def test_workspace_flags_take_the_change_then_the_current_then_the_standard() -> None:
    """A change wins, then what was there, then the control's standard."""
    controls = WorkspaceFeatureFlagsControls(
        {
            WorkspaceFeature.HABITS: FeatureControl.USER,
            WorkspaceFeature.CHORES: FeatureControl.USER,
            WorkspaceFeature.DOCS: FeatureControl.ALWAYS_ON,
        }
    )

    flags = controls.validate_and_complete(
        {WorkspaceFeature.HABITS: True}, {WorkspaceFeature.CHORES: True}
    )

    assert flags == {
        WorkspaceFeature.HABITS: True,
        WorkspaceFeature.CHORES: True,
        WorkspaceFeature.DOCS: True,
    }
    assert controls.standard_flag_for(WorkspaceFeature.DOCS) is True


def test_workspace_flags_leave_out_features_the_controls_do_not_know() -> None:
    """Only the controls' features are in the result."""
    controls = WorkspaceFeatureFlagsControls(
        {WorkspaceFeature.HABITS: FeatureControl.USER}
    )

    flags = controls.validate_and_complete({WorkspaceFeature.CHORES: True}, {})

    assert flags == {WorkspaceFeature.HABITS: False}


def test_workspace_flags_are_checked_against_their_controls() -> None:
    """A change the control forbids is refused."""
    with pytest.raises(InputValidationError, match="Cannot enable slack-tasks"):
        LOCAL_WORKSPACE_FEATURE_FLAGS_CONTROLS.validate_and_complete(
            {WorkspaceFeature.SLACK_TASKS: True}, {}
        )


@pytest.mark.parametrize(
    "controls",
    [
        HOSTED_GLOBAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
        LOCAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
    ],
)
def test_the_workspace_controls_cover_every_feature(
    controls: WorkspaceFeatureFlagsControls,
) -> None:
    """And the basic flags are allowed by them."""
    assert set(controls.controls) == set(WorkspaceFeature)
    assert set(BASIC_WORKSPACE_FEATURE_FLAGS) == set(WorkspaceFeature)
    assert (
        controls.validate_and_complete(BASIC_WORKSPACE_FEATURE_FLAGS, {})
        == BASIC_WORKSPACE_FEATURE_FLAGS
    )


def test_the_user_controls_cover_every_feature() -> None:
    """And the basic flags are allowed by them."""
    assert set(USER_FEATURE_FLAGS_CONTROLS.controls) == set(UserFeature)
    assert (
        USER_FEATURE_FLAGS_CONTROLS.validate_and_complete(BASIC_USER_FEATURE_FLAGS, {})
        == BASIC_USER_FEATURE_FLAGS
    )


def test_the_basic_lists_are_the_features_on() -> None:
    """Of the basic flags."""
    assert BASIC_USER_FEATURE_FLAGS_ARR == [UserFeature.GAMIFICATION]
    assert BASIC_WORKSPACE_FEATURE_FLAGS_ARR == [
        WorkspaceFeature.TODO_TASK,
        WorkspaceFeature.HABITS,
        WorkspaceFeature.DOCS,
    ]


def test_the_controls_go_to_the_database_and_back() -> None:
    """Keyed by feature."""
    assert (
        stored_and_read_back(LOCAL_WORKSPACE_FEATURE_FLAGS_CONTROLS)
        == LOCAL_WORKSPACE_FEATURE_FLAGS_CONTROLS
    )
    assert (
        stored_and_read_back(USER_FEATURE_FLAGS_CONTROLS) == USER_FEATURE_FLAGS_CONTROLS
    )
