from enum import StrEnum


class LicenseChannel(StrEnum):
    HOSTED = "hosted"
    SELF_HOSTED = "self-hosted"

    def __str__(self) -> str:
        return str(self.value)
