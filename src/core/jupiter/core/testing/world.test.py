"""Tests for the world the tests of core run in."""

from jupiter.core.testing.world import World
from sqlalchemy import DateTime, text
from sqlalchemy.dialects.postgresql import JSONB


async def test_the_postgres_schema_has_what_the_repositories_write(
    postgres_world: World,
) -> None:
    """Every column a repository writes is there, of the type it is declared.

    The world's database is made by the Postgres migrations, which are written by
    hand. A composite value written to a text column comes back as its JSON text,
    which its decoder may not read, and a time written to a column without a time
    zone is turned into the session's local time.
    """
    async with postgres_world.uow() as uow:
        # The repositories make their tables as they are first asked for.
        state = vars(uow)
        for entity_type in state["_entity_repository_factories"]:
            uow.get_for(entity_type)
        for record_type in state["_record_repository_factories"]:
            uow.get_for_record(record_type)
        for repository_type in state["_repository_factories"]:
            uow.get(repository_type)
        rows = await state["_connection"].execute(
            text(
                "SELECT table_name, column_name, data_type "
                "FROM information_schema.columns "
                "WHERE table_schema = current_schema()"
            )
        )
        actual = {(row[0], row[1]): row[2] for row in rows}
        tables = list(state["_metadata"].tables.values())
    names = {table.name for table in tables}
    assert {"crm_entity_indexing_map", "search_entity_indexing_map"} <= names

    assert len(tables) > 100
    missing = [
        f"{table.name}.{column.name}"
        for table in tables
        for column in table.columns
        if (table.name, column.name) not in actual
    ]
    not_jsonb = [
        f"{table.name}.{column.name} is {actual[(table.name, column.name)]}"
        for table in tables
        for column in table.columns
        if isinstance(column.type, JSONB)
        and actual.get((table.name, column.name), "jsonb") != "jsonb"
    ]
    without_a_time_zone = [
        f"{table.name}.{column.name} is {actual[(table.name, column.name)]}"
        for table in tables
        for column in table.columns
        if isinstance(column.type, DateTime)
        and column.type.timezone
        and actual.get((table.name, column.name), "timestamp with time zone")
        != "timestamp with time zone"
    ]
    assert missing == []
    assert not_jsonb == []
    assert without_a_time_zone == []
