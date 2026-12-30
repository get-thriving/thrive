"""The name of a device."""

from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.value import hashable_value


@hashable_value
class DeviceName(EntityName):
    """The name of a device."""
