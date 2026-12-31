"""The key that signs what we send to Apple."""

from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from jupiter.core.common.private_key_pem import normalized_private_key_pem
from jupiter.framework.realm.realm import only_in_realm
from jupiter.framework.value import SecretValue, secret_value


@secret_value
@only_in_realm()
class ApplePushKey(SecretValue):
    """The key that signs what we send to Apple, one for all of our apps."""

    team_id: str
    key_id: str
    private_key: EllipticCurvePrivateKey

    @staticmethod
    def from_pem(team_id: str, key_id: str, raw_pem: str) -> "ApplePushKey":
        """Read the `.p8` file that Apple gives, however the environment has it."""
        try:
            private_key = load_pem_private_key(
                normalized_private_key_pem(raw_pem).encode(), password=None
            )
        except ValueError:
            # What it says could have a part of the key.
            raise ValueError("The Apple push key is not a private key") from None
        if not isinstance(private_key, EllipticCurvePrivateKey):
            raise ValueError("The Apple push key is not an elliptic curve one")
        return ApplePushKey(team_id, key_id, private_key)
