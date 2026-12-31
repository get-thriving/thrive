from enum import StrEnum


class JupiterArchivalReason(StrEnum):
    ADMIN = "admin"
    GC = "gc"
    SYNC = "sync"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
