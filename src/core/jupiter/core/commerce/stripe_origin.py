"""Where a thing in Stripe was made: the instance, environment and universe."""

from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.universe import Universe
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class StripeOrigin(CompositeValue):
    """The deployment a customer or a subscription in Stripe belongs to.

    Several deployments can share one Stripe account (a developer's sandbox is
    used by whichever local instance is running), and Stripe tells all of them
    about everything. What commerce makes in Stripe is stamped with where it was
    made, and what carries someone else's stamp is left alone.
    """

    instance: Instance
    env: Env
    universe: Universe
