import os

import httpx
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

from .db import local


def user(token=Depends(HTTPBearer())):
    if local():
        if token.credentials in ("student", "second", "admin"):
            return token.credentials
    elif os.getenv("SUPABASE_URL", "").startswith("https://") and os.getenv(
        "SUPABASE_ANON_KEY"
    ):
        try:
            r = httpx.get(
                os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/user",
                headers={
                    "apikey": os.environ["SUPABASE_ANON_KEY"],
                    "Authorization": "Bearer " + token.credentials,
                },
                timeout=6,
            )
            if (
                r.is_success
                and r.json().get("email_confirmed_at")
                and not r.json().get("is_anonymous")
            ):
                return r.json()["id"]
        except (httpx.HTTPError, KeyError, ValueError):
            raise HTTPException(503, "Authentication unavailable")
    raise HTTPException(401, "Invalid session")


def admin(owner=Depends(user)):
    if os.getenv("VERCEL"):
        raise HTTPException(403, "Desktop only")
    if owner not in (["admin"] if local() else os.getenv("ADMIN_IDS", "").split(",")):
        raise HTTPException(403, "Admin access required")
    return owner
