"""What the repository of machine access domains does, on each backend. See ADR 0027."""

from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.testing.world import World


async def repository_is(world: World, repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(MachineAccessDomain), repository)


async def a_domain_is_loaded_by_its_user(world: World) -> None:
    """Each user has one, and it is found from them."""
    async with world.uow() as uow:
        domain = await uow.get_for(MachineAccessDomain).load_by_parent(
            world.user_ref_id
        )
        again = await uow.get_for(MachineAccessDomain).load_by_id(domain.ref_id)

    assert domain.user.ref_id == world.user_ref_id
    assert again == domain
