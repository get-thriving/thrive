"""Load the device a user is on."""

from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.core.users.sub.device.root import Device
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork


class LoadCurrentDeviceService:
    """Load the device a user is on, by the id it goes by."""

    async def do_it(
        self, uow: DomainUnitOfWork, user_ref_id: EntityId, device_id: DeviceId
    ) -> Device | None:
        """The device, or None when it isn't among those of the user."""
        devices = await uow.get_for(Device).find_all_generic(
            parent_ref_id=user_ref_id, allow_archived=False, device_id=device_id
        )
        return devices[0] if devices else None
