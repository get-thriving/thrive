"""A file that came with an email that was sent."""

from jupiter.framework.value import CompositeValue, value


@value
class SentMessageAttachment(CompositeValue):
    """A text file attached to a message the no-op email sender kept."""

    file_name: str
    text: str
