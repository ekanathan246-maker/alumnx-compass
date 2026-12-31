"""Local Windows credential storage, scoped to the signed-in user."""

import ctypes as c
import json
import os
import re
from pathlib import Path
from urllib.parse import quote

vault = Path(__file__).resolve().parents[1] / ".compass.dpapi"


class Blob(c.Structure):
    _fields_ = [("size", c.c_uint32), ("ptr", c.c_void_p)]


def transform(data, protect):
    buf = c.create_string_buffer(data)
    src = Blob(len(data), c.addressof(buf))
    dst = Blob()
    lib = c.windll.crypt32
    func = lib.CryptProtectData if protect else lib.CryptUnprotectData
    if not func(c.byref(src), None, None, None, None, 1, c.byref(dst)):
        raise OSError("Windows credential protection unavailable")
    try:
        return c.string_at(dst.ptr, dst.size)
    finally:
        c.windll.kernel32.LocalFree(c.c_void_p(dst.ptr))


def load_private():
    if os.name != "nt" or not vault.exists() or os.getenv("COMPASS_MODE") == "local":
        return
    for name, value in json.loads(transform(vault.read_bytes(), False)).items():
        if not os.getenv(name):
            os.environ[name] = value


def settings(uri, password, key):
    user = "postgres.slvkwwykzwrckerwmvzd"
    raw = uri.strip().strip("\"'")
    if not raw:
        raise ValueError("Field 1 is empty. Copy the Session pooler Host or URI.")
    if "@" in raw:
        login, raw = raw.rsplit("@", 1)
        if not re.match(r"^postgres(?:ql)?://" + re.escape(user) + r"(?::|$)", login):
            raise ValueError(
                "Field 1 needs the AI Agentic Compass session pooler. Copy just the Host under View parameters."
            )
    match = re.fullmatch(
        r"([a-z0-9-]+\.pooler\.supabase\.com)(?::(\d+))?(?:/postgres/?)?(?:\?[^\s]*)?",
        raw,
        re.I,
    )
    if not match:
        raise ValueError(
            "Field 1 needs the pooler Host ending in .pooler.supabase.com. Copy only the Host value from Session pooler."
        )
    if match[2] not in (None, "5432"):
        raise ValueError(
            "Field 1 has the wrong port. Select Session pooler on port 5432."
        )
    host = match[1].lower()
    if (
        not password.strip()
        or password.strip() in ("[YOUR-PASSWORD]", "[YOUR_PASSWORD]")
        or password.startswith(("postgres://", "postgresql://"))
    ):
        raise ValueError("Field 2 needs the database password alone, exactly as saved.")
    if len(key.strip()) < 20 or "://" in key or any(ch.isspace() for ch in key.strip()):
        raise ValueError(
            "Field 3 needs the full Gemini API key. Use the copy icon in Google AI Studio."
        )
    return dict(
        DATABASE_URL=f"postgresql://{user}:{quote(password, safe='')}@{host}:5432/postgres?sslmode=require",
        GEMINI_API_KEY=key.strip(),
        GEMINI_MODEL="gemini-3.1-flash-lite",
    )


def paste_value(field):
    import tkinter as tk
    from tkinter import messagebox

    try:
        value = field.clipboard_get().rstrip("\r\n")
    except tk.TclError:
        value = ""
    if not value or "\n" in value or "\r" in value:
        messagebox.showwarning(
            "Paste",
            "Copy one value, then click Paste again.",
            parent=field.winfo_toplevel(),
        )
        return "break"
    field.delete(0, "end")
    field.insert(0, value)
    field.focus_set()
    return "break"


def setup():
    import tkinter as tk
    from tkinter import messagebox, ttk

    root = tk.Tk()
    root.title("AI Agentic Compass | Host setup")
    root.geometry("+80+80")
    root.attributes("-topmost", True)
    root.after(2200, lambda: root.attributes("-topmost", False))
    panel = ttk.Frame(root, padding=22)
    panel.pack()
    ttk.Label(panel, text="AI Agentic Compass", font=("Segoe UI", 16, "bold")).pack(
        anchor="w"
    )
    ttk.Label(
        panel,
        text="Saved locally with Windows encryption. No values are sent by this form.",
    ).pack(pady=8)
    fields = []
    for label in [
        "1. Session pooler Host or full URI (port 5432)",
        "Database password (original characters)",
        "Google AI Studio Gemini API key",
    ]:
        ttk.Label(panel, text=label).pack(anchor="w", pady=(10, 3))
        row = ttk.Frame(panel)
        row.pack(fill="x")
        field = ttk.Entry(row, width=55, show="*")
        field.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Paste", command=lambda f=field: paste_value(f)).pack(
            side="right", padx=(6, 0)
        )
        for shortcut in ("<Control-v>", "<Control-V>", "<Shift-Insert>", "<Button-3>"):
            field.bind(shortcut, lambda event: paste_value(event.widget))
        fields.append(field)

    def save():
        try:
            values = settings(*(f.get() for f in fields))
        except ValueError as error:
            messagebox.showerror("Check field", str(error), parent=root)
            return
        temp = vault.with_suffix(".dpapi.tmp")
        temp.write_bytes(transform(json.dumps(values).encode(), True))
        temp.replace(vault)
        messagebox.showinfo(
            "Saved locally",
            "Credentials saved. Return to chat and say ready for the live tests.",
        )
        root.destroy()

    ttk.Button(panel, text="Save encrypted settings", command=save).pack(pady=18)
    fields[0].focus()
    root.mainloop()


if __name__ == "__main__":
    setup()
