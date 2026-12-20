from __future__ import annotations

from vulpes_work.core.config import get_settings


def configured_oidc_client():
    """Create the Google OIDC client with Authlib-managed ID-token validation.

    Authlib owns discovery, Authorization Code exchange, state/nonce validation,
    ID-token signature/issuer/audience/expiry validation and PKCE S256 verifier
    storage. No JWT parsing or signature code is implemented by this application.
    """
    settings = get_settings()
    issuer = settings.oidc_issuer or "https://accounts.google.com"
    client_id = settings.oidc_client_id
    client_secret = settings.oidc_client_secret
    if not client_id or not client_secret:
        raise ValueError("OIDC_CLIENT_ID e OIDC_CLIENT_SECRET precisam estar configurados")
    if issuer != "https://accounts.google.com":
        raise ValueError("Na Fase 1, somente Google OIDC é permitido")
    try:
        from authlib.integrations.starlette_client import OAuth
    except ImportError as exc:
        raise RuntimeError("Instale Authlib para habilitar OIDC") from exc
    oauth = OAuth()
    oauth.register(
        name="vulpes_google",
        server_metadata_url=f"{issuer}/.well-known/openid-configuration",
        client_id=client_id,
        client_secret=client_secret,
        client_kwargs={
            "scope": "openid email profile",
            "code_challenge_method": "S256",
        },
    )
    return oauth.vulpes_google, issuer
