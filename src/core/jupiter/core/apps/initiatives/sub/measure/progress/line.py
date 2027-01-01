"""Where something should be by now, going in straight lines."""

from jupiter.framework.base.adate import ADate


def value_on_line(points: list[tuple[ADate, float]], day: ADate) -> float:
    """The value on a day, going in a straight line from each point to the next.

    The points are in the order of their days, with at least one of them. Before the
    first it is the first's value, and after the last it is the last's.
    """
    before_date, before_value = points[0]
    for date, value in points:
        if day < date:
            if day <= before_date:
                return before_value
            part = day.days_since(before_date) / date.days_since(before_date)
            return before_value + (value - before_value) * part
        before_date, before_value = date, value
    return before_value
