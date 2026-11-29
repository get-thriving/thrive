from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
