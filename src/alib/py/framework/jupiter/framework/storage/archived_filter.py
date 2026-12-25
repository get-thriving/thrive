"""Which archived rows a query lets through."""

from typing import TypeVar

from jupiter.framework.value import EnumValue
from sqlalchemy import ColumnElement, Table, true

_ReasonT = TypeVar("_ReasonT", bound=EnumValue)


def archived_filter(
    table: Table, allow_archived: bool | _ReasonT | list[_ReasonT]
) -> ColumnElement[bool]:
    """The rows `allow_archived` lets through.

    Every row when it is true, the live rows when it is false, and else the live
    rows and the rows archived for the reason, or one of the reasons, it gives.
    """
    if allow_archived is True:
        return true()
    live = table.c.archived.is_(False)
    if allow_archived is False:
        return live
    reasons = allow_archived if isinstance(allow_archived, list) else [allow_archived]
    return live | table.c.archival_reason.in_([str(reason.value) for reason in reasons])
