"""Whether a device gets nudges, as its user sees it."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.value import CompositeValue, value


@value
class DeviceNotifications(CompositeValue):
    """Whether a device gets nudges, as its user sees it: without where they are sent."""

    device_ref_id: EntityId
    is_on: bool
    # Whether there is somewhere to send them to. There isn't once the user logged out
    # there, or the browser or phone stopped taking them.
    is_connected: bool
