"""The status of a subscription, as Stripe says it."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class SubscriptionStatus(EnumValue):
    """The status of a subscription, as Stripe says it (its `status` field)."""

    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"
    TRIALING = "trialing"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNPAID = "unpaid"
    PAUSED = "paused"

    @property
    def is_over(self) -> bool:
        """Whether the subscription is finished for good, and will not renew."""
        return self in (
            SubscriptionStatus.CANCELED,
            SubscriptionStatus.INCOMPLETE_EXPIRED,
        )
