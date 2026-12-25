"""The error of a shelf that is stuck, which the sample app has its own handlers for."""


class ShelfJammedError(Exception):
    """A shelf is stuck and cannot be used."""
