"""Windows-only, separate encrypted storage for the Alumnx search URL."""

import os
from urllib.parse import urlsplit

from .private_settings import paste_value, transform, vault

path = vault.with_suffix(".dpapi.jobs")


def validate(value):
    value = value.strip()
    u = urlsplit(value)
    if (
        u.scheme != "https"
        or u.netloc not in ("api.alumnx.com", "alumnx.com", "www.alumnx.com")
        or "mcp" not in u.path.lower()
        or u.fragment
        or any(c.isspace() for c in value)
        or u.path.rstrip("/").endswith("/xxxx")
    ):
        raise ValueError()
    return value


def endpoint():
    value = os.getenv("ALUMNX_MCP_URL")
    if (
        not value
        and os.name == "nt"
        and os.getenv("COMPASS_MODE") != "local"
        and path.exists()
    ):
        value = transform(path.read_bytes(), False).decode()
    return validate(value) if value else ""


def setup():
    import tkinter as tk
    from tkinter import messagebox, ttk

    win = tk.Tk()
    win.title("Compass | Alumnx Jobs")
    win.geometry("+80+80")
    win.attributes("-topmost", True)
    win.after(2200, lambda: win.attributes("-topmost", False))
    panel = ttk.Frame(win, padding=22)
    panel.pack()
    ttk.Label(panel, text="Connect Alumnx Jobs", font=("Segoe UI", 16, "bold")).pack(
        anchor="w"
    )
    ttk.Label(
        panel, text="Paste the personal server URL from Connect through MCP."
    ).pack(pady=12)
    row = ttk.Frame(panel)
    row.pack()
    field = ttk.Entry(row, width=54, show="*")
    field.pack(side="left")
    ttk.Button(row, text="Paste", command=lambda: paste_value(field)).pack(
        side="left", padx=6
    )
    field.bind("<Control-v>", lambda e: paste_value(field))

    def save():
        try:
            url = validate(field.get())
        except ValueError:
            messagebox.showerror(
                "Check URL",
                "Use the full HTTPS MCP link from Alumnx Jobs. If rejected, share only the hostname, never the path or token.",
            )
            return
        temp = path.with_suffix(".jobs.tmp")
        temp.write_bytes(transform(url.encode(), True))
        temp.replace(path)
        messagebox.showinfo(
            "Saved locally", "Encrypted MCP link saved. Return to chat and say Ready."
        )
        win.destroy()

    ttk.Button(panel, text="Save encrypted link", command=save).pack(pady=14)
    ttk.Label(panel, text="Keeps your Gemini and database settings unchanged.").pack()
    field.focus_set()
    win.mainloop()


if __name__ == "__main__":
    setup()
