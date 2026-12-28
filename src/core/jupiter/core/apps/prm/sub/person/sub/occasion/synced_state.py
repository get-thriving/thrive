"""What an occasion's tasks and blocks were last generated from (ADR 0029)."""

from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.common.birthday import Birthday
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class OccasionSyncedState(CompositeValue):
    """The fields of an occasion that its tasks and blocks are made from.

    Its name, kind and date, as last synced. Its scheduling params are not
    copied onto them, so a change to them leaves the occasion in sync.
    """

    name: OccasionName
    kind: OccasionKind
    date: Birthday
    synced_time: Timestamp

    def same_values_as(self, other: "OccasionSyncedState") -> bool:
        """Whether both hold the same values, whenever they were taken."""
        return (
            self.name == other.name
            and self.kind == other.kind
            and self.date == other.date
        )
