"""Tests for the command that shows the smart lists."""

from pathlib import Path

from jupiter.cli.command.smart_list_show import SmartListShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.apps.smart_lists.sub.item.use_case.archive import (
    SmartListItemArchiveArgs,
    SmartListItemArchiveUseCase,
)
from jupiter.core.apps.smart_lists.sub.item.use_case.create import (
    SmartListItemCreateArgs,
    SmartListItemCreateUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
)
from jupiter.core.apps.smart_lists.use_case.archive import (
    SmartListArchiveArgs,
    SmartListArchiveUseCase,
)
from jupiter.core.apps.smart_lists.use_case.create import (
    SmartListCreateArgs,
    SmartListCreateUseCase,
)
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.url import URL
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World


async def test_shows_the_lists_and_their_items_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-items the items of a list, done or not, come under it."""
    books = await a_smart_list(world, "Books")
    await a_smart_list_item(world, books.ref_id, "Dune")

    without = await run_command(world, tmp_path, SmartListShow)
    with_items = await run_command(world, tmp_path, SmartListShow, "--include-items")

    assert without.splitlines()[:2] == ["🏛️  Smart Lists", "┗━━ #1 Books"]
    assert "Dune" not in without
    assert with_items.splitlines()[:3] == [
        "🏛️  Smart Lists",
        "┗━━ #1 Books",
        "    ┗━━ #1 Dune 🔲",
    ]


async def test_shows_the_icon_the_tags_the_link_and_what_is_done(
    world: World, tmp_path: Path
) -> None:
    """A done item with a link and a tag, and with --allow-archived what is
    archived too."""
    books = (
        await world.execute(
            SmartListCreateUseCase,
            SmartListCreateArgs(name=SmartListName("Books"), icon=EntityIcon("📚")),
        )
    ).new_smart_list
    done = (
        await world.execute(
            SmartListItemCreateUseCase,
            SmartListItemCreateArgs(
                smart_list_ref_id=books.ref_id,
                name=SmartListItemName("Dune"),
                is_done=True,
                url=URL("https://example.com/dune"),
            ),
        )
    ).new_smart_list_item
    await dress_up(
        world, smart_list_item_link(done), contact=False, location=False, note=False
    )
    gone = await a_smart_list_item(world, books.ref_id, "Emma")
    await world.execute(
        SmartListItemArchiveUseCase, SmartListItemArchiveArgs(ref_id=gone.ref_id)
    )
    films = await a_smart_list(world, "Films")
    await world.execute(SmartListArchiveUseCase, SmartListArchiveArgs(films.ref_id))

    shown = await run_command(
        world,
        tmp_path,
        SmartListShow,
        "--include-items",
        "--include-tags",
        "--allow-archived",
    )

    assert [line.rstrip() for line in shown.splitlines()[1:5]] == [
        "┣━━ #1 📚 Books",
        "┃   ┣━━ #1 Dune ✅ #home https://example.com/dune",
        "┃   ┗━━ #2 Emma 🔲",
        "┗━━ #2 Films",
    ]
