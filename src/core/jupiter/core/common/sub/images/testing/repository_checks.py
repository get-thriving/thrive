"""What every repository of the images domain does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

from jupiter.core.common.sub.images.root import (
    THE_IMAGE_DOMAIN_REF_ID,
    ImageDomainRepository,
)
from jupiter.core.testing.world import World


async def repository_is(world: World, image_domain_repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(ImageDomainRepository), image_domain_repository)


async def the_image_domain_is_loaded(world: World) -> None:
    """The one the migrations made."""
    async with world.uow() as uow:
        domain = await uow.get(ImageDomainRepository).load_the_image_domain()

    assert domain.ref_id == THE_IMAGE_DOMAIN_REF_ID
    assert not domain.archived
