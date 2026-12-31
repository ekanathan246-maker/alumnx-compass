"""Opt-in Codex launcher for a clean, dedicated session only."""
import os
import shutil
import subprocess
import tempfile
from .fuse_setup import read


def plugin_env(host, keys):
    return dict(TRACE_TO_LANGFUSE="true", LANGFUSE_CODEX_PUBLIC_KEY=keys[0],
                LANGFUSE_CODEX_SECRET_KEY=keys[1], LANGFUSE_CODEX_BASE_URL=host,
                LANGFUSE_CODEX_USER_ID="compass-demo", LANGFUSE_CODEX_ENVIRONMENT="development",
                LANGFUSE_CODEX_SKILL_TAGS="false", LANGFUSE_CODEX_DEBUG="false")


def launch():
    config = read()
    if not config:
        raise SystemExit("Save project keys using Connect Langfuse first.")
    exe = shutil.which("codex.exe")
    if not exe:
        raise SystemExit("Codex CLI is required.")
    print("This starts a new Codex CLI session in an empty temporary directory.")
    print("Langfuse can receive prompts, responses, screenshots and tool inputs and outputs.")
    print("Only use synthetic questions. Never paste secrets, resume a session or open private files.")
    if input("Type TRACE to begin this session only: ").strip() != "TRACE":
        return
    env = os.environ.copy()
    env.update(plugin_env(*config))
    with tempfile.TemporaryDirectory(prefix="compass-demo-") as folder:
        raise SystemExit(subprocess.call([exe,"--sandbox","read-only"], env=env, cwd=folder))


if __name__ == "__main__":
    launch()
