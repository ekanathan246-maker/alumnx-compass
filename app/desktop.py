"""Personal loopback launcher. Public Uvicorn deployments never import this module."""

import os
import secrets
import socket
import threading
import time
import webbrowser

import uvicorn
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .auth import admin, user
from .db import local
from .main import app, dist


def start():
    if not (dist / "index.html").exists():
        raise SystemExit("Build frontend first")
    app.state.desktop = True
    token = secrets.token_urlsafe(48)
    owner = "compass-desktop" if not local() else "admin"
    if not local():
        os.environ["ADMIN_IDS"] = owner
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    def personal(req: Request, auth=Depends(HTTPBearer())):
        if req.client.host != "127.0.0.1" or not secrets.compare_digest(
            auth.credentials.encode(), token.encode()
        ):
            raise HTTPException(401)
        return owner

    app.dependency_overrides[user] = personal
    app.dependency_overrides[admin] = personal
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(app, proxy_headers=False, access_log=False)
        )

        def launch():
            while not server.started:
                time.sleep(0.1)
            target = "&view=evaluate" if os.getenv("COMPASS_OPEN_EVALUATION") == "1" else ""
            webbrowser.open(f"http://127.0.0.1:{port}/#desktop={token}{target}")

        threading.Thread(target=launch, daemon=True).start()
        server.run(sockets=[sock])


if __name__ == "__main__":
    start()
