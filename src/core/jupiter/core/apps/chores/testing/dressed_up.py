"""A chore with all it can own, in a `World`.

Apart from the builders, which the publish builders use, as what it hangs off
a chore uses those.
"""

from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_time_block,
    chore_link,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World


async def a_dressed_up_chore(world: World) -> Chore:
    """A published chore with its task, a time block, and all else it can own."""
    chore = await a_chore(world)
    await a_chore_time_block(world, chore)
    await dress_up(world, chore_link(chore), publish=True)
    return chore
