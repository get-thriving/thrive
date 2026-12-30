"""Users in time zones where it is another day than in UTC, for tests about days."""

from jupiter.core.common.timezone import Timezone
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.update_action import UpdateAction

NEW_YORK = Timezone("America/New_York")
SYDNEY = Timezone("Australia/Sydney")

# Nine in the evening of the 30th of June in New York. It is already the next
# day, month and quarter in UTC, and in London.
NEW_YORK_EVENING = Timestamp.from_components(2026, 7, 1, 1, 0)

# Eight in the morning of the 1st of July in Sydney. It is still the day, month
# and quarter before in UTC.
SYDNEY_MORNING = Timestamp.from_components(2026, 6, 30, 22, 0)


async def move_to(
    world: World, timezone: Timezone, *, as_user: EntityId | None = None
) -> None:
    """Have a user live in a time zone, the world's user unless told otherwise."""
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(as_user or world.user_ref_id)
        await uow.get_for(User).save(
            user.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                timezone=UpdateAction.change_to(timezone),
            )
        )


async def spend_the_evening_in_new_york(world: World) -> None:
    """Have the world's user live in New York, where the 30th of June is ending."""
    await move_to(world, NEW_YORK)
    world.time.set(NEW_YORK_EVENING)
