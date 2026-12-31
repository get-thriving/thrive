"""Builders for API keys, MCP keys and OAuth grants, on a `World`. See ADR 0027."""

from typing import Final

from jupiter.core.common.system_url import SystemUrl
from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.machine_access.sub.api_key.api_key_external import APIKeyExternal
from jupiter.core.machine_access.sub.api_key.name import APIKeyName
from jupiter.core.machine_access.sub.api_key.use_case.create import (
    APIKeyCreateArgs,
    APIKeyCreateUseCase,
)
from jupiter.core.machine_access.sub.mcp_key.mcp_key_external import MCPKeyExternal
from jupiter.core.machine_access.sub.mcp_key.name import MCPKeyName
from jupiter.core.machine_access.sub.mcp_key.use_case.create import (
    MCPKeyCreateArgs,
    MCPKeyCreateUseCase,
)
from jupiter.core.machine_access.sub.oauth_grant.client_id import OAuthClientId
from jupiter.core.machine_access.sub.oauth_grant.oauth_code_external import (
    OAuthCodeExternal,
)
from jupiter.core.machine_access.sub.oauth_grant.oauth_refresh_token_external import (
    OAuthRefreshTokenExternal,
)
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_challenge import (
    PkceCodeChallenge,
)
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_challenge_method import (
    PkceCodeChallengeMethod,
)
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_verifier import (
    PkceCodeVerifier,
)
from jupiter.core.machine_access.sub.oauth_grant.resource import OAuthResource
from jupiter.core.machine_access.sub.oauth_grant.use_case.create import (
    OAuthGrantCreateArgs,
    OAuthGrantCreateUseCase,
)
from jupiter.core.machine_access.sub.oauth_grant.use_case.token_exchange import (
    OAuthTokenExchangeArgs,
    OAuthTokenExchangeUseCase,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId

# The example of RFC 7636: a verifier, and the S256 challenge made from it.
VERIFIER: Final[PkceCodeVerifier] = PkceCodeVerifier(
    "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
)
CHALLENGE: Final[PkceCodeChallenge] = PkceCodeChallenge(
    "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
)
CLIENT: Final[OAuthClientId] = OAuthClientId("https://claude.ai/client.json")
REDIRECT: Final[SystemUrl] = SystemUrl("http://127.0.0.1:53682/callback")
RESOURCE: Final[OAuthResource] = OAuthResource("https://mcp.example.com/mcp")


async def machine_access_domain_ref_id(
    world: World, user_ref_id: EntityId | None = None
) -> EntityId:
    """The id of the machine access domain of a user, the world's own unless given."""
    async with world.uow() as uow:
        domain = await uow.get_for(MachineAccessDomain).load_by_parent(
            user_ref_id or world.user_ref_id
        )
    return domain.ref_id


async def create_api_key(
    world: World, name: str = "Laptop", *, as_user: EntityId | None = None
) -> APIKeyExternal:
    """An API key made the way the web app makes one, with its secret."""
    result = await world.execute(
        APIKeyCreateUseCase, APIKeyCreateArgs(name=APIKeyName(name)), as_user=as_user
    )
    return result.api_key


async def create_mcp_key(
    world: World, name: str = "Claude", *, as_user: EntityId | None = None
) -> MCPKeyExternal:
    """An MCP key made the way the web app makes one, with its secret."""
    result = await world.execute(
        MCPKeyCreateUseCase, MCPKeyCreateArgs(name=MCPKeyName(name)), as_user=as_user
    )
    return result.mcp_key


async def start_grant(
    world: World, *, as_user: EntityId | None = None
) -> OAuthCodeExternal:
    """A grant the user consented to, and the one-time code the app gets for it."""
    result = await world.execute(
        OAuthGrantCreateUseCase,
        OAuthGrantCreateArgs(
            client_id=CLIENT,
            redirect_uri=REDIRECT,
            resource=RESOURCE,
            code_challenge=CHALLENGE,
            code_challenge_method=PkceCodeChallengeMethod.S256,
        ),
        as_user=as_user,
    )
    return result.code


async def redeem(world: World, code: OAuthCodeExternal) -> OAuthRefreshTokenExternal:
    """Redeem a grant's code, as the app does, and return its first refresh token."""
    result = await world.execute(
        OAuthTokenExchangeUseCase,
        OAuthTokenExchangeArgs(
            code=code,
            code_verifier=VERIFIER,
            client_id=CLIENT,
            redirect_uri=REDIRECT,
            resource=RESOURCE,
        ),
        as_user=AS_GUEST,
    )
    return result.refresh_token


async def connected_grant(
    world: World, *, as_user: EntityId | None = None
) -> OAuthRefreshTokenExternal:
    """A grant whose code was redeemed: an app connected to the user's account."""
    return await redeem(world, await start_grant(world, as_user=as_user))
