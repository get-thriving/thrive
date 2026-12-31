"""The made-up keys the fake OAuth clients use. See ADR 0027."""

from cryptography.fernet import Fernet

# The key refresh tokens are encrypted with, for the length of a test run.
REFRESH_TOKEN_KEY = Fernet.generate_key().decode()

FAKE_CLIENT_SECRET = "not-a-client-secret"  # nosec B105 - made up for the test

# Apple's private key is only parsed when a request is made, which a fake never does.
FAKE_APPLE_PRIVATE_KEY = "not a PEM"
