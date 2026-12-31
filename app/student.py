"""Run the student sign-in flow on the configured localhost callback URL."""
import os
import threading
import time
import webbrowser

import uvicorn
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .db import local
from .main import app


def start():
    if local():
        raise SystemExit("Configure Supabase server mode before using Student Login.")
    os.environ["ADMIN_IDS"] = ""
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=3000,
                                           proxy_headers=False, access_log=False))

    def open_login():
        while not server.started:
            time.sleep(0.1)
        webbrowser.open("http://localhost:3000")

    threading.Thread(target=open_login, daemon=True).start()
    server.run()


if __name__ == "__main__":
    start()
