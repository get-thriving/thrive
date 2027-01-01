"""The name of an initiative."""

from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.value import hashable_value


@hashable_value
class InitiativeName(EntityName):
    """The initiative name."""
