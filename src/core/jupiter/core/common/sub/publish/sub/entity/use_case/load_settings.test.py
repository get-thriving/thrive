"""Tests for loading the settings of publishing."""

from jupiter.core.common.sub.publish.sub.entity.root import ALLOWED_PUBLISH_OWNER_TYPES
from jupiter.core.common.sub.publish.sub.entity.use_case.load_settings import (
    PublishEntityLoadSettingsArgs,
    PublishEntityLoadSettingsUseCase,
)
from jupiter.core.testing.world import World


async def test_the_settings_say_which_entities_can_be_published(world: World) -> None:
    """In a stable order."""
    result = await world.execute(
        PublishEntityLoadSettingsUseCase, PublishEntityLoadSettingsArgs()
    )

    assert result.allowed_publish_owner_entity_types == sorted(
        ALLOWED_PUBLISH_OWNER_TYPES
    )
