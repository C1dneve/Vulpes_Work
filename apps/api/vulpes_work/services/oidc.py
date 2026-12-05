from __future__ import annotations

import os


def configured_oidc_client():
    """Create an Authlib OIDC client from environment configuration.

    Metadata discovery and token exchange happen only when a user explicitly follows the
    login/callback routes. They are not performed during application startup or tests.
    """
    issuer = os.getenv("OIDC_ISSUER", "").strip().rstrip("/")
    client_id = os.getenv("OIDC_CLIENT_ID", "").strip()
    client_secret = os.getenv("OIDC_CLIENT_SECRET", "").strip()
    if not issuer or not client_id or not client_secret:
        raise ValueError("OIDC_ISSUER, OIDC_CLIENT_ID e OIDC_CLIENT_SECRET precisam estar configurados")
    if issuer != "https://accounts.google.com":
        raise ValueError("Na Fase 1, somente Google OIDC é permitido (OIDC_ISSUER=https://accounts.google.com)")
    try:
        from authlib.integrations.starlette_client import OAuth
    except ImportError as exc:
        raise RuntimeError("Instale Authlib para habilitar OIDC") from exc
    oauth = OAuth()
    oauth.register(
        name="vulpes_oidc",
        server_metadata_url=f"{issuer}/.well-known/openid-configuration",
        client_id=client_id,
        client_secret=client_secret,
        client_kwargs={"scope": "openid email profile"},
    )
    return oauth.vulpes_oidc, issuer
