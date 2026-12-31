"""What the person-circle link repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.prm.sub.person_circle_links.root import PersonCircleLink
from jupiter.core.apps.prm.testing.builders import a_circle, a_person, the_prm
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)


async def repositories_are(world: World, links: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for_record(PersonCircleLink), links)


async def a_link_is_made_kept_and_removed(world: World) -> None:
    """Once per person and circle."""
    prm = await the_prm(world)
    grace = await a_person(world)
    friends = await a_circle(world)
    link = PersonCircleLink.new_link(
        make_domain_context(), prm.ref_id, grace.ref_id, friends.ref_id
    )

    async with world.uow() as uow:
        await uow.get_for_record(PersonCircleLink).create(link)
    with pytest.raises(RecordAlreadyExistsError):
        async with world.uow() as uow:
            await uow.get_for_record(PersonCircleLink).create(link)
    async with world.uow() as uow:
        repository = uow.get_for_record(PersonCircleLink)
        await repository.save(link)
        loaded = await repository.load_by_key_optional(link.raw_key)
        await repository.remove(link.raw_key)
        gone = await repository.load_by_key_optional(link.raw_key)
    with pytest.raises(RecordNotFoundError):
        async with world.uow() as uow:
            await uow.get_for_record(PersonCircleLink).remove(link.raw_key)
    with pytest.raises(RecordNotFoundError):
        async with world.uow() as uow:
            await uow.get_for_record(PersonCircleLink).save(link)

    assert loaded == link
    assert gone is None


async def links_are_found_by_their_prm(world: World) -> None:
    """One or several of them."""
    prm = await the_prm(world)
    friends = await a_circle(world)
    grace = await a_person(world, circles=[friends])
    alan = await a_person(world, "Alan Turing", circles=[friends])

    async with world.uow() as uow:
        repository = uow.get_for_record(PersonCircleLink)
        by_one = await repository.find_all(prm.ref_id)
        by_many = await repository.find_all([prm.ref_id])

    assert {link.person_ref_id for link in by_one} == {grace.ref_id, alan.ref_id}
    assert by_many == by_one
