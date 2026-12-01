from enum import StrEnum


class PriceLookupKey(StrEnum):
    HOSTED_MONTHLY = "hosted_monthly"
    HOSTED_YEARLY = "hosted_yearly"
    SELFHOSTED_YEARLY = "selfhosted_yearly"

    def __str__(self) -> str:
        return str(self.value)
