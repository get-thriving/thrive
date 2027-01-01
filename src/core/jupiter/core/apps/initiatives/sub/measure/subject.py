"""What can be an outcome or an effort of an initiative."""

from dataclasses import dataclass
from typing import Final

from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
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
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


@dataclass(frozen=True)
class InitiativeSubjectKind:
    """A kind of thing that can be an outcome or an effort.

    It can be either. The bias is only the one it has unless the user says.
    """

    tag: NamedEntityTag
    feature: WorkspaceFeature
    bias: InitiativeMeasureRole
    targets: tuple[type[OneOfInitiativeTarget], ...]


_ALL: Final[tuple[InitiativeSubjectKind, ...]] = (
    InitiativeSubjectKind(
        NamedEntityTag.METRIC,
        WorkspaceFeature.METRICS,
        InitiativeMeasureRole.OUTCOME,
        (InitiativeMetricTarget,),
    ),
    InitiativeSubjectKind(
        NamedEntityTag.SMART_LIST,
        WorkspaceFeature.SMART_LISTS,
        InitiativeMeasureRole.OUTCOME,
        (InitiativeSmartListTarget,),
    ),
    InitiativeSubjectKind(
        NamedEntityTag.BIG_PLAN,
        WorkspaceFeature.BIG_PLANS,
        InitiativeMeasureRole.EFFORT,
        (InitiativeBigPlanTarget,),
    ),
    InitiativeSubjectKind(
        NamedEntityTag.HABIT,
        WorkspaceFeature.HABITS,
        InitiativeMeasureRole.EFFORT,
        (InitiativeShareTarget, InitiativeTimesTarget),
    ),
    InitiativeSubjectKind(
        NamedEntityTag.CHORE,
        WorkspaceFeature.CHORES,
        InitiativeMeasureRole.EFFORT,
        (InitiativeShareTarget, InitiativeTimesTarget),
    ),
)

INITIATIVE_SUBJECT_KINDS: Final[dict[str, InitiativeSubjectKind]] = {
    kind.tag.value: kind for kind in _ALL
}


def check_subject(subject: EntityLink, target: OneOfInitiativeTarget) -> None:
    """Check that something can be in an initiative, with a target of its kind."""
    kind = INITIATIVE_SUBJECT_KINDS.get(subject.the_type)
    if kind is None or subject != EntityLink.std(subject.the_type, subject.ref_id):
        raise InputValidationError(
            f"{subject.the_type} cannot be an outcome or an effort of an initiative"
        )
    if not isinstance(target, kind.targets):
        raise InputValidationError(
            f"{subject.the_type} does not take a {target.kind} target"
        )
