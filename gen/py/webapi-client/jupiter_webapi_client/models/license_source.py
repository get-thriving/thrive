from enum import StrEnum


class LicenseSource(StrEnum):
    MANUAL = "manual"
    STRIPE = "stripe"
    UPLOAD = "upload"

    def __str__(self) -> str:
        return str(self.value)
