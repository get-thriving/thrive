from enum import StrEnum


class LicenseHolderKind(StrEnum):
    INSTANCE = "instance"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
