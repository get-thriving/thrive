"""The account that sends to Android devices, through Firebase."""

import json

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from jupiter.framework.realm.realm import only_in_realm
from jupiter.framework.value import SecretValue, secret_value


@secret_value
@only_in_realm()
class FirebaseAccount(SecretValue):
    """The Google service account that sends to Android devices, through Firebase."""

    project_id: str
    email: str
    private_key: RSAPrivateKey

    @staticmethod
    def from_json(raw: str) -> "FirebaseAccount":
        """Read the key file that Google gives for a service account."""
        try:
            account = json.loads(raw)
            project_id = account["project_id"]
            email = account["client_email"]
            private_key = load_pem_private_key(
                account["private_key"].encode(), password=None
            )
        except (ValueError, KeyError, TypeError, AttributeError):
            # What it says could have a part of the key.
            raise ValueError("Not the key of a Google service account") from None
        if (
            not isinstance(project_id, str)
            or not isinstance(email, str)
            or not isinstance(private_key, RSAPrivateKey)
        ):
            raise ValueError("Not the key of a Google service account")
        return FirebaseAccount(project_id, email, private_key)
