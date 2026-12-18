"""Tests for counting the seats an instance uses."""

from jupiter.core.admin.service.count_seats_used import CountSeatsUsedService
from jupiter.core.licensing.testing.sqlite_world import (
    NOW,
    LicensingWorld,
    run_in_licensing_world,
)


# A seat is a user who is here, or an invite that is still open.
def test_archived_users_and_closed_invites_do_not_count() -> None:
    """Only pending invites and users who are not archived."""

    async def scenario(world_: LicensingWorld) -> int:
        admin = await world_.user(60)
        await world_.user(50)
        await world_.user(50, archived=True)
        await world_.invite(admin, "pending@example.com", invited_days_ago=1)
        await world_.invite(admin, "expired@example.com", invited_days_ago=45)
        return await CountSeatsUsedService().do_it(world_.uow, NOW)

    assert run_in_licensing_world(scenario) == 3
