"""What is wanted of a measure, whatever it is of."""

from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget

OneOfInitiativeTarget = (
    InitiativeMetricTarget
    | InitiativeSmartListTarget
    | InitiativeShareTarget
    | InitiativeTimesTarget
    | InitiativeBigPlanTarget
)
