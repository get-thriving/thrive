"""Session storage for the CLI app."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.realm.realm import RealmCodecRegistry, RealmDecodingError
from jupiter.framework.secure import secure_class


class SessionInfoNotFoundError(Exception):
    """Error raised when a session is not found."""


@dataclass(frozen=True)
class SessionInfo:
    """Information about the session."""

    auth_token_ext: AuthTokenExt


@secure_class
class SessionStorage:
    """Session storage for the CLI app."""

    _session_info_path: Final[Path]
    _realm_codec_registry: Final[RealmCodecRegistry]

    def __init__(
        self, session_info_path: Path, realm_codec_registry: RealmCodecRegistry
    ) -> None:
        """Constructor."""
        self._session_info_path = session_info_path
        self._realm_codec_registry = realm_codec_registry

    def load(self) -> SessionInfo:
        """Load session data."""
        session_info = self.load_optional()
        if session_info is None:
            raise SessionInfoNotFoundError("No session info found")
        return session_info

    def load_optional(self) -> SessionInfo | None:
        """Load session data, and return null if it isn't there or can't be read."""
        try:
            with self._session_info_path.open() as f:
                session_dict = json.loads(f.read())
            if (
                not isinstance(session_dict, dict)
                or "auth_token_ext" not in session_dict
            ):
                return None
            auth_token_ext = self._realm_codec_registry.db_decode(
                AuthTokenExt, session_dict["auth_token_ext"]
            )
            return SessionInfo(auth_token_ext=auth_token_ext)
        except (FileNotFoundError, json.JSONDecodeError, RealmDecodingError):
            return None

    def store(self, session: SessionInfo) -> None:
        """Store session data."""
        with self._session_info_path.open("w") as f:
            session_dict = json.dumps(
                {
                    "auth_token_ext": self._realm_codec_registry.db_encode(
                        session.auth_token_ext
                    ),
                },
                indent=4,
            )
            f.write(session_dict)

    def clear(self) -> None:
        """Clear data stored in session."""
        try:
            self._session_info_path.unlink()
        except FileNotFoundError:
            pass
