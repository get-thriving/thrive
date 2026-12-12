"""A file attached to an email."""

from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class EmailAttachment(CompositeValue):
    """A text file that goes along with an email, such as a license."""

    file_name: str
    text: str
