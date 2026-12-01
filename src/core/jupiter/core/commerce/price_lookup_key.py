"""What a subscription is for: a price of the catalog, by its lookup key."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class PriceLookupKey(EnumValue):
    """A price of the catalog, by the lookup key it has in Stripe.

    The prices are managed in Terraform (infra/terraform.tf), and always
    referred to by lookup key, never by Stripe's id for them.
    """

    HOSTED_MONTHLY = "hosted_monthly"
    HOSTED_YEARLY = "hosted_yearly"
    SELFHOSTED_YEARLY = "selfhosted_yearly"
