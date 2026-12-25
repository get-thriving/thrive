"""The storages a unit test can run on. See ADR 0027."""

from typing import Final, Literal

Backend = Literal["sqlite", "postgres"]
BACKENDS: Final[tuple[Backend, ...]] = ("sqlite", "postgres")
