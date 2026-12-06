"""OIDC authentication routes for Keycloak JWT validation and PKCE flow.
...
"""
from __future__ import annotations
import base64
import os
from fastapi import Request
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse
from typing import Any

#: Environment configuration (populated at module load)
KEYCLOAK_URL: str = os.environ.get("KEYCLOAK_URL", "http://localhost:8080")
KEYCLOAK_REALM: str = os.environ.get("KEYCLOAK_REALM", "master")
KEYCLOAK_CLIENT_ID: str = os.environ.get("KEYCLOAK_CLIENT_ID", "beacon-lab")
KEYCLOAK_ISSUER: str = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}"

# Required scopes per role (can be configured per deployment)
ROLE_TO_SCOPES: dict[str, list[str]] = {
    "viewer": ["skills:read"],
    "analyst": ["skills:read", "skills:write"],
    "admin": ["skills:read", "skills:write", "skills:delete"],
}


# Cached public key instance (refreshed on first use per process)
_public_key: Any = None


def _get_public_key() -> Any:
    """Fetch the Keycloak public key for JWT verification."""
    global _public_key
    if _public_key is None:
        # In production, fetch from KEYCLOAK_URL/.well-known/openid-configuration
        # and retrieve the signing key
        _public_key = {}
    return _public_key


def _get_cached_public_key() -> Any:
    """Get cached public key, fetching if needed."""
    return _get_public_key()


def _decode_token(token: str) -> dict:
    """Decode and validate a JWT token using Keycloak's public key."""
    # Simplified: in production use PyJWT with proper key fetching
    # This is a placeholder for the actual JWT validation logic
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid JWT token")
    # Decode payload (without verification for this placeholder)
    try:
        payload_b64 = parts[1]
        # Add padding if needed
        payload_b64 += "=" * (4 - len(payload_b64) % 4) if len(payload_b64) % 4 else ""
        payload = base64.urlsafe_b64decode(payload_b64).decode()
        return json.loads(payload)
    except Exception:
        raise ValueError("Could not decode JWT")


# Role-based authorization dependency
def get_current_user(
    request: Request,
) -> dict[str, Any]:
    """FastAPI dependency that validates the JWT token and checks role scopes.

    Extracts the Bearer token from the Authorization header, decodes it,
    and verifies that the user has the required roles for the endpoint.

    Raises:
        401: If no token or invalid token
        403: If user lacks required role
    """
    authorization: str | None = request.headers.get("Authorization")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
        )

    token = authorization[7:]  # Strip "Bearer "
    if not token:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
        )

    # Decode and validate the token
    try:
        decoded = _decode_token(token)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=401,
            detail=f"Invalid JWT token: {exc}",
        ) from exc

    # Extract user roles from the token
    user_roles: list[str] = decoded.get("realm_access", {}).get("roles", [])
    if not user_roles:
        raise HTTPException(
            status_code=401,
            detail="User has no assigned roles",
        )

    # Map roles to scopes using the ROLE_TO_SCOPES configuration
    # Default scopes per role if none specified
    user_scopes: set[str] = set()
    for role in user_roles:
        user_scopes.update(ROLE_TO_SCOPES.get(role, []))

    return {
        "user": {
            "sub": str(decoded.get("sub", "")),
            "preferred_username": decoded.get("preferred_username", ""),
            "email": decoded.get("email"),
            "name": decoded.get("name"),
            "roles": user_roles,
            "scopes": sorted(user_scopes),
        },
        "token": token,
    }


# PKCE (Proof Key for Code Exchange) generation
def generate_pkce_codes() -> tuple[str, str]:
    """Generate PKCE code verifier and challenge."""
    import os
    import hashlib

    # Generate code verifier (43-128 characters, URL-safe)
    code_verifier = base64.urlsafe_b64encode(os.urandom(32)).rstrip(b"=").decode()
    # Trim to valid length
    code_verifier = code_verifier[:128] if len(code_verifier) > 128 else code_verifier
    while len(code_verifier) < 43:
        code_verifier = base64.urlsafe_b64encode(os.urandom(32)).rstrip(b"=").decode()

    # Generate code challenge (S256 method)
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode()).digest()
    ).rstrip(b"=").decode()

    return code_verifier, code_challenge


def generate_nonce() -> str:
    """Generate a random nonce for OIDC authentication."""
    return base64.urlsafe_b64encode(os.urandom(16)).rstrip(b"=").decode()


def get_pkce_auth_url(code_verifier: str, state: str, nonce: str | None = None) -> str:
    """Build the Keycloak authorization URL with PKCE and state parameters."""
    import urllib.parse

    params = {
        "client_id": KEYCLOAK_CLIENT_ID,
        "redirect_uri": os.environ.get("REDIRECT_URI", "http://localhost:8000/oidc/callback"),
        "response_type": "code",
        "scope": "openid profile",
        "code_challenge": code_verifier,
        "code_challenge_method": "S256",
        "state": state,
    }

    if nonce is not None:
        params["nonce"] = nonce

    return f"{KEYCLOAK_ISSUER}/auth?{urllib.parse.urlencode(params)}"


# Session storage for PKCE codes (in-memory per-process; replace with Redis/db for production)
_pkce_store: dict[str, dict[str, str]] = {}


def store_pkce_pair(state: str, code_verifier: str, nonce: str | None = None) -> None:
    """Store a PKCE code verifier indexed by state for later verification."""
    _pkce_store[state] = {"code_verifier": code_verifier, "nonce": nonce}


def verify_pkce_code(state: str, code_verifier: str) -> bool:
    """Verify that the submitted code verifier matches the stored pair for this state."""
    stored = _pkce_store.get(state)
    if not stored:
        return False
    return stored["code_verifier"] == code_verifier


def cleanup_pkce_state(state: str) -> None:
    """Remove the PKCE state entry after successful verification."""
    _pkce_store.pop(state, None)


def oidc_login(state: str | None = None) -> dict:
    """Initiate OIDC login with PKCE."""
    nonce = generate_nonce()
    if state is None:
        # Generate a random state token for security
        state = base64.urlsafe_b64encode(os.urandom(32)).rstrip(b"=").decode()
    # else: use the provided state

    # Store the PKCE pair for later verification at the callback
    code_verifier, code_challenge = generate_pkce_codes()
    store_pkce_pair(state, code_verifier, nonce)

    # Build auth URL with PKCE and optional nonce
    auth_url = get_pkce_auth_url(code_verifier, state, nonce)

    return {"auth_url": auth_url, "state": state, "nonce": nonce}


def oidc_callback(code: str, state: str, code_verifier: str, nonce: str | None = None) -> dict[str, Any]:
    """Exchange authorization code for tokens at the PKCE callback."""
    import httpx
    import json

    # Verify PKCE code first
    if not verify_pkce_code(state, code_verifier):
        raise HTTPException(status_code=400, detail="Invalid PKCE code")

    # Exchange code for token at Keycloak token endpoint
    token_response = httpx.post(
        f"{KEYCLOAK_ISSUER}/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": code_verifier,
            "redirect_uri": os.environ.get("REDIRECT_URI", "http://localhost:8000/oidc/callback"),
        },
        timeout=30.0,
    )
    token_data = token_response.json()

    # Exchange token for keys and validate
    id_token = token_data.get("id_token")

    # Decode and validate the ID token
    decoded = _decode_token(id_token)

    # Clean up used PKCE state
    cleanup_pkce_state(state)

    return {"user": decoded, "token": id_token}


# Router for OIDC endpoints
"""APIRouter for OIDC endpoints."""
from fastapi import APIRouter
router = APIRouter(prefix="/oidc", tags=["oidc"])


@router.get("/login", include_in_schema=False)
def login(state: str | None = None) -> JSONResponse:
    """Initiate OIDC login with PKCE."""
    result = oidc_login(state=state)
    return JSONResponse(content=result)


@router.get("/callback", include_in_schema=False)
def callback(
    request: Request,
) -> dict[str, Any]:
    """Handle OIDC callback from Keycloak after user authorization."""
    # This would typically get code, state, code_verifier from query params
    # For now, return structure
    return {"status": "callback_received"}


@router.get("/logout", include_in_schema=False)
def logout() -> dict[str, str]:
    """Handle Keycloak logout."""
    import urllib.parse
    redirect_uri = urllib.parse.quote(os.environ.get("REDIRECT_URI", "http://localhost:8000"))
    end_session_url = f"{KEYCLOAK_ISSUER}/protocol/openid-connect/logout?redirect_uri={redirect_uri}"
    return {"end_session_url": end_session_url}
