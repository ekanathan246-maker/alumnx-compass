"""Encrypted Langfuse project credentials for the current Windows user."""
import json
import re
from .private_settings import transform, vault, paste_value

file = vault.with_name(".compass.dpapi.langfuse")
hosts = {"EU": "https://cloud.langfuse.com", "US": "https://us.cloud.langfuse.com",
         "Japan": "https://jp.cloud.langfuse.com"}


def config(region, public, secret):
    keys = public.strip(), secret.strip()
    for key, prefix in zip(keys, ("pk-lf-", "sk-lf-")):
        if not re.fullmatch(prefix + r"[A-Za-z0-9_-]{12,}", key):
            raise ValueError("Check the key starting with " + prefix)
    return hosts[region], keys


def read():
    if not file.exists():
        return None
    return config(*json.loads(transform(file.read_bytes(), False)))


def setup():
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("AI Agentic Compass | Langfuse Cloud")
    root.attributes("-topmost", True)
    root.after(3500, lambda: root.attributes("-topmost", False))
    box = ttk.Frame(root, padding=24)
    box.pack()
    ttk.Label(box, text="Connect Langfuse Cloud", font=("Segoe UI", 16, "bold")).pack(anchor="w")
    ttk.Label(box, text="Choose the region matching your Langfuse browser address.").pack(anchor="w", pady=8)
    labels = {r+"   "+h:r for r,h in hosts.items()}
    region = ttk.Combobox(box, state="readonly", values=list(labels))
    region.current(0)
    region.pack(fill="x")
    fields = []
    for label in ["Public key   pk-lf-...", "Secret key   sk-lf-..."]:
        ttk.Label(box, text=label).pack(anchor="w", pady=(12,3))
        row = ttk.Frame(box)
        row.pack(fill="x")
        field = ttk.Entry(row, width=48, show="*")
        fields.append(field)
        field.pack(side="left", expand=True, fill="x")
        ttk.Button(row, text="Paste", command=lambda f=field:paste_value(f)).pack(side="right", padx=5)
        for shortcut in ("<Control-v>", "<Control-V>", "<Shift-Insert>", "<Button-3>"):
            field.bind(shortcut, lambda e: paste_value(e.widget))
    ttk.Label(box, text="Windows encrypts both keys for your account. Restart Compass after saving.\nOnly stage names, random IDs, timing and status go to Langfuse.").pack(pady=14)

    def save():
        data = [labels[region.get()]] + [f.get().strip() for f in fields]
        try:
            config(*data)
            tmp = file.with_suffix(".langfuse.tmp")
            tmp.write_bytes(transform(json.dumps(data).encode(), True))
            tmp.replace(file)
        except ValueError as e:
            messagebox.showerror("Check keys", str(e), parent=root)
            return
        except OSError:
            messagebox.showerror("Save failed", "Windows could not save encrypted settings.", parent=root)
            return
        messagebox.showinfo("Saved", "Keys encrypted locally. Return to chat and say ready.", parent=root)
        root.destroy()

    def disconnect():
        if messagebox.askyesno("Disconnect", "Remove the local Langfuse keys? Restart Compass afterwards.",parent=root):
            file.unlink(missing_ok=True)
            root.destroy()

    ttk.Button(box, text="Save encrypted keys", command=save).pack()
    if file.exists():
        ttk.Button(box, text="Disconnect", command=disconnect).pack(pady=5)
    fields[0].focus_set()
    root.mainloop()


if __name__ == "__main__":
    setup()
