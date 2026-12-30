"""Load a device of a user."""

from jupiter.core.users.sub.device.root import Device
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork, EntityNotFoundError


class LoadDeviceForUserService:
    """Load a device of a user, and never one of somebody else."""

    async def do_it(
        self, uow: DomainUnitOfWork, user_ref_id: EntityId, ref_id: EntityId
    ) -> Device:
        """Load the device, or fail as if there was none when it isn't the user's."""
        device = await uow.get_for(Device).load_by_id(ref_id)
        if device.user.ref_id != user_ref_id:
            raise EntityNotFoundError(f"Device with id {ref_id} does not exist")
        return device
