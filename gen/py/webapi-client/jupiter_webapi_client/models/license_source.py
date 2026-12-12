from enum import StrEnum


class LicenseSource(StrEnum):
    INITIAL = "initial"
    MANUAL = "manual"
    STRIPE = "stripe"
    UPLOAD = "upload"

    def __str__(self) -> str:
        return str(self.value)
