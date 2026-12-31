"""Reading a user's picture back, in a `World`."""

from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def avatar_pointer(
    world: World, user_ref_id: EntityId | None = None
) -> EntityId | None:
    """The image the user points at, whether it is there or not."""
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(user_ref_id or world.user_ref_id)
    return user.avatar_image_ref_id


async def image_or_none(world: World, ref_id: EntityId) -> Image | None:
    """The image row with ``ref_id``, archived or not, if it is still there."""
    async with world.uow() as uow:
        try:
            return await uow.get_for(Image).load_by_id(ref_id, allow_archived=True)
        except EntityNotFoundError:
            return None


async def point_avatar_at(
    world: World, ref_id: EntityId | None, user_ref_id: EntityId | None = None
) -> None:
    """Make the user point at ``ref_id``, whatever is there."""
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(user_ref_id or world.user_ref_id)
        await uow.get_for(User).save(user.change_avatar(world.domain_context(), ref_id))
