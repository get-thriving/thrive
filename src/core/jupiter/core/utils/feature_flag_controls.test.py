"""Tests for which feature flag controls an instance uses."""

import pytest
from jupiter.core.features import (
    HOSTED_GLOBAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
    LOCAL_WORKSPACE_FEATURE_FLAGS_CONTROLS,
    USER_FEATURE_FLAGS_CONTROLS,
)
from jupiter.core.hosting import Hosting
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.utils.feature_flag_controls import infer_feature_flag_controls


def test_a_local_instance_controls_workspaces_as_local() -> None:
    """Users as everywhere."""
    users, workspaces = infer_feature_flag_controls(
        make_global_properties(hosting=Hosting.LOCAL)
    )

    assert users == USER_FEATURE_FLAGS_CONTROLS
    assert workspaces == LOCAL_WORKSPACE_FEATURE_FLAGS_CONTROLS


@pytest.mark.parametrize("hosting", [Hosting.HOSTED_GLOBAL, Hosting.SELF_HOSTED])
def test_other_instances_control_workspaces_as_hosted(hosting: Hosting) -> None:
    """Self-hosted ones too."""
    users, workspaces = infer_feature_flag_controls(
        make_global_properties(hosting=hosting)
    )

    assert users == USER_FEATURE_FLAGS_CONTROLS
    assert workspaces == HOSTED_GLOBAL_WORKSPACE_FEATURE_FLAGS_CONTROLS
