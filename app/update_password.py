"""Replace only the saved database password in the current user's Windows vault."""
import json
from urllib.parse import urlsplit
from .private_settings import transform, vault, settings, paste_value


def replace_password(password):
    data = json.loads(transform(vault.read_bytes(), False))
    host = urlsplit(data["DATABASE_URL"]).hostname
    updated = settings(host, password, data["GEMINI_API_KEY"])
    data["DATABASE_URL"] = updated["DATABASE_URL"]
    tmp = vault.with_suffix(".dpapi.password.tmp")
    tmp.write_bytes(transform(json.dumps(data).encode(), True))
    tmp.replace(vault)


def setup():
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("AI Agentic Compass | Supabase password")
    box = ttk.Frame(root, padding=24)
    box.pack()
    ttk.Label(box, text="Update database password", font=("Segoe UI",16,"bold")).pack(anchor="w")
    ttk.Label(box, text="Paste the current Supabase database password only.\nYour saved host and Gemini key stay unchanged.").pack(pady=12)
    row = ttk.Frame(box)
    row.pack()
    field = ttk.Entry(row, width=40, show="*")
    field.pack(side="left")
    ttk.Button(row,text="Paste",command=lambda:paste_value(field)).pack(side="right")
    def save():
        try:
            replace_password(field.get())
        except Exception:
            messagebox.showerror("Unable to update", "Check the password or use Connect Compass to set up all fields.",parent=root)
            return
        messagebox.showinfo("Saved","Local password updated. Restart Compass.",parent=root)
        root.destroy()
    ttk.Button(box,text="Save encrypted password",command=save).pack(pady=12)
    field.focus_set()
    root.mainloop()


if __name__ == "__main__":
    setup()
