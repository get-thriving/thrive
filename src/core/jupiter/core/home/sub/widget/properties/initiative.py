"""The properties of an initiative home widget."""

from typing import Literal

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.value import CompositeValue, value


@value
class InitiativeHomeWidgetProperties(CompositeValue):
    """The properties of an initiative home widget.

    The widget shows this one initiative in full, or nothing until one is chosen.
    """

    kind: Literal["initiative"]
    initiative_ref_id: EntityId | None

    @staticmethod
    def new(initiative_ref_id: EntityId | None) -> "InitiativeHomeWidgetProperties":
        """Build the properties of an initiative widget."""
        return InitiativeHomeWidgetProperties(
            kind="initiative", initiative_ref_id=initiative_ref_id
        )
