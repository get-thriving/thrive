"""What the user repository does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.root import User, UserNotFoundError, UserRepository
from jupiter.framework.base.entity_id import EntityId


async def repository_is(world: World, repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(User), repository)


async def has_some_once_someone_signed_up(world: World) -> None:
    """The world's user counts."""
    async with world.uow() as uow:
        assert await uow.get(UserRepository).has_any()


async def loads_a_user_by_email_address(world: World) -> None:
    """The address a user signed up with finds them."""
    async with world.uow() as uow:
        user = await uow.get(UserRepository).load_by_email_address(
            EmailAddress("ada@example.com")
        )

    assert user.ref_id == world.user_ref_id


async def raises_for_an_unknown_email_address(world: World) -> None:
    """No user, no guess."""
    async with world.uow() as uow:
        with pytest.raises(UserNotFoundError):
            await uow.get(UserRepository).load_by_email_address(
                EmailAddress("nobody@example.com")
            )


async def raises_its_own_error_for_an_unknown_id(world: World) -> None:
    """Loading a user who is not there says it is a user who is missing."""
    async with world.uow() as uow:
        with pytest.raises(UserNotFoundError):
            await uow.get_for(User).load_by_id(EntityId("999"))


async def finds_light_users_by_ref_id(world: World) -> None:
    """Only the users asked for come back, unknown ids are skipped."""
    grace_ref_id, _ = await world.sign_up(
        EmailAddress("grace@example.com"), name="Grace"
    )

    async with world.uow() as uow:
        users = await uow.get(UserRepository).find_all_light_by_ref_ids(
            [grace_ref_id, EntityId("999")]
        )

    assert [(u.ref_id, str(u.name), str(u.email_address)) for u in users] == [
        (grace_ref_id, "Grace", "grace@example.com")
    ]


async def finds_no_light_users_for_no_ref_ids(world: World) -> None:
    """An empty ask is an empty answer."""
    async with world.uow() as uow:
        assert await uow.get(UserRepository).find_all_light_by_ref_ids([]) == []


async def searches_by_name_or_email_prefix_in_name_order(world: World) -> None:
    """A prefix of the name or of the address matches, case aside."""
    await world.sign_up(EmailAddress("grace@example.com"), name="Grace")
    await world.sign_up(EmailAddress("alan@example.com"), name="Alan")

    async with world.uow() as uow:
        by_name = await uow.get(UserRepository).search_by_name_or_email("A", 10)
        by_email = await uow.get(UserRepository).search_by_name_or_email(" GRACE@ ", 10)

    assert [str(u.name) for u in by_name] == ["Ada", "Alan"]
    assert [str(u.name) for u in by_email] == ["Grace"]


async def search_respects_the_limit_and_the_exclusions(world: World) -> None:
    """At most `limit` users, never an excluded one."""
    await world.sign_up(EmailAddress("alan@example.com"), name="Alan")
    await world.sign_up(EmailAddress("alice@example.com"), name="Alice")

    async with world.uow() as uow:
        users = await uow.get(UserRepository).search_by_name_or_email(
            "a", 1, exclude_ref_ids=[world.user_ref_id]
        )
        none_excluded = await uow.get(UserRepository).search_by_name_or_email(
            "a", 10, exclude_ref_ids=[]
        )

    assert [str(u.name) for u in users] == ["Alan"]
    assert [str(u.name) for u in none_excluded] == ["Ada", "Alan", "Alice"]


async def search_leaves_archived_users_out(world: World) -> None:
    """An archived user is not found."""
    grace_ref_id, _ = await world.sign_up(
        EmailAddress("grace@example.com"), name="Grace"
    )
    async with world.uow() as uow:
        grace = await uow.get_for(User).load_by_id(grace_ref_id)
        await uow.get_for(User).save(
            grace.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        users = await uow.get(UserRepository).search_by_name_or_email("grace", 10)

    assert users == []


async def search_treats_like_wildcards_as_text(world: World, query: str) -> None:
    """`%`, `_` and a backslash in a query match only themselves."""
    async with world.uow() as uow:
        users = await uow.get(UserRepository).search_by_name_or_email(query, 10)

    assert users == []
