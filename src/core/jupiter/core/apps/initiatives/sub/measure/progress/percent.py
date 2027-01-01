"""Percents, as they are shown."""


def percent_of(done: int, total: int) -> int:
    """A whole percent of some things done.

    What is shown is also what is judged, so two out of three is 67. It is 100 only
    when all of them are done.
    """
    if done == total:
        return 100
    return min(99, int(100 * done / total + 0.5))
