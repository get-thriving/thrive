from enum import StrEnum


class InviteStatus(StrEnum):
    EXPIRED = "expired"
    PENDING = "pending"
    REVOKED = "revoked"
    USED = "used"

    def __str__(self) -> str:
        return str(self.value)
