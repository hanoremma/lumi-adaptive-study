from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client

from app.core.config import settings


_bearer_scheme = HTTPBearer(auto_error=False)


def require_supabase(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> Client:
    """Create a user-scoped client so Supabase RLS sees the caller's JWT."""
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase belum dikonfigurasi. Isi SUPABASE_URL dan SUPABASE_ANON_KEY.",
        )

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer access token Supabase diperlukan.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    client = create_client(settings.supabase_url, settings.supabase_anon_key)
    client.postgrest.auth(credentials.credentials)
    return client
