"""A habit with all it can own, in a `World`.

Apart from the builders, which the publish builders use, as what it hangs off
a habit uses those.
"""

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_time_block,
    habit_link,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World


async def a_dressed_up_habit(world: World) -> Habit:
    """A published habit with its task, a time block, and all else it can own."""
    habit = await a_habit(world)
    await a_habit_time_block(world, habit)
    await dress_up(world, habit_link(habit), publish=True)
    return habit
