"""Tests for what is wanted of a measure, whatever it is of."""

from typing import Any, cast

import pytest
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.one_of import (
    OneOfInitiativeTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.apps.initiatives.testing.measures import checkpoints
from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.realm.realm import DatabaseRealm

_AT_THE_END = checkpoints((50, None))


@pytest.mark.parametrize(
    "target",
    [
        InitiativeMetricTarget.new(InitiativeTargetSide.AT_LEAST, _AT_THE_END),
        InitiativeSmartListTarget.new(_AT_THE_END),
        InitiativeShareTarget.new(_AT_THE_END),
        InitiativeTimesTarget.new(_AT_THE_END),
        InitiativeBigPlanTarget.new(None),
    ],
)
def test_each_target_comes_back_as_itself(target: Any) -> None:
    """Though some look the same but for their kind."""
    registry = realm_codec_registry()
    any_target = cast(type[Any], OneOfInitiativeTarget)
    raw = registry.get_encoder(any_target, DatabaseRealm).encode(target)

    assert registry.get_decoder(any_target, DatabaseRealm).decode(raw) == (target)
