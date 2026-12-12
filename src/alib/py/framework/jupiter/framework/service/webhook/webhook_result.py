"""What a webhook decided about a delivery."""

import enum


@enum.unique
class WebhookResult(enum.Enum):
    """What a webhook decided about a delivery.

    A webhook that fails raises, and the service answers with a server error.
    Senders of webhooks deliver again on any answer that isn't a success, so
    that is what makes a failure that might pass get another try.
    """

    # It was taken, whether it was acted on or ignored: the sender can stop.
    ACCEPTED = "accepted"
    # It is not one we accept (a bad signature, a body that makes no sense): the
    # sender is told, and delivering the same thing again will not help.
    REFUSED = "refused"
