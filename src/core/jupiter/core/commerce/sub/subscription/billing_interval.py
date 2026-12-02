"""How often a price bills."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class BillingInterval(EnumValue):
    """How often a price bills, which is how long a license it buys lasts."""

    MONTHLY = "monthly"
    YEARLY = "yearly"
