"""epoch - convert Unix timestamps and ISO 8601 dates both ways, with a live clock."""
import json
import os
import re
import tkinter as tk
from datetime import datetime, timedelta, timezone
from tkinter import ttk

HISTORY_MAX = 50


def config_dir(name="epoch"):
    base = os.environ.get("APPDATA") if os.name == "nt" else os.path.expanduser("~/.config")
    path = os.path.join(base or os.path.expanduser("~"), name)
    os.makedirs(path, exist_ok=True)
    return path


def parse_input(text):
    """Parse seconds, milliseconds or ISO 8601 text into an aware UTC datetime."""
    text = text.strip()
    if not text:
        raise ValueError("Enter a timestamp or an ISO 8601 date")
    if re.fullmatch(r"-?\d+(\.\d+)?", text):
        value = float(text)
        if abs(value) >= 1e11:  # too large for seconds: treat as milliseconds
            value /= 1000.0
        try:
            return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=value)
        except OverflowError:
            raise ValueError("Timestamp is out of range")
    iso = re.sub(r"[zZ]$", "+00:00", text.replace(" ", "T", 1))
    try:
        parsed = datetime.fromisoformat(iso)
    except ValueError:
        raise ValueError("Not a number or an ISO 8601 date such as 2026-12-17T09:30:00Z")
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()  # naive input is read as local time
    return parsed.astimezone(timezone.utc)


def parse_offset(text):
    """'+05:30', '-8', 'UTC' -> timezone."""
    text = text.strip().upper().replace("UTC", "").replace("GMT", "") or "+0"
    m = re.fullmatch(r"([+-])?(\d{1,2})(?::?(\d{2}))?", text)
    if not m or int(m.group(2)) > 14 or int(m.group(3) or 0) > 59:
        raise ValueError("Offset looks like +05:30 or -8")
    delta = timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0))
    return timezone(-delta if m.group(1) == "-" else delta)


def relative(then, now):
    seconds = int((now - then).total_seconds())
    future = seconds < 0
    seconds = abs(seconds)
    for name, size in (("year", 31536000), ("month", 2592000), ("day", 86400),
                       ("hour", 3600), ("minute", 60)):
        if seconds >= size:
            n = seconds // size
            label = "%d %s%s" % (n, name, "" if n == 1 else "s")
            break
    else:
        return "just now" if seconds < 5 else "%d seconds %s" % (seconds, "from now" if future else "ago")
    return "in " + label if future else label + " ago"


def describe(moment, offset):
    now = datetime.now(timezone.utc)
    secs = moment.timestamp()
    return [
        ("Unix seconds", "%d" % secs if secs == int(secs) else "%.3f" % secs),
        ("Unix milliseconds", "%d" % round(secs * 1000)),
        ("ISO 8601 (UTC)", moment.isoformat().replace("+00:00", "Z")),
        ("Local", moment.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z (UTC%z)")),
        ("At offset", moment.astimezone(offset).isoformat()),
        ("Relative", relative(moment, now)),
    ]


class Epoch:
    def __init__(self, root):
        self.root = root
        root.title("epoch")
        root.geometry("640x520")
        self.history_path = os.path.join(config_dir(), "history.json")
        self.history = self.load_history()
        self.rows = {}
        self.build()
        self.tick()
        root.bind("<Control-n>", lambda e: self.use_now())
        root.bind("<Control-l>", lambda e: self.entry.focus_set())

    def load_history(self):
        try:
            with open(self.history_path) as fh:
                data = json.load(fh)
            return [str(x) for x in data][:HISTORY_MAX]
        except (OSError, ValueError, TypeError):
            return []

    def build(self):
        self.clock = ttk.Label(self.root, font=("TkFixedFont", 14), padding=8)
        self.clock.pack(fill="x")
        top = ttk.Frame(self.root, padding=(8, 0))
        top.pack(fill="x")
        self.entry = ttk.Entry(top)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.convert())
        self.entry.bind("<KeyRelease>", lambda e: self.convert(record=False))
        ttk.Label(top, text="  Offset").pack(side="left")
        self.offset = ttk.Entry(top, width=8)
        self.offset.insert(0, "+00:00")
        self.offset.pack(side="left")
        self.offset.bind("<KeyRelease>", lambda e: self.convert(record=False))
        ttk.Button(top, text="Now", command=self.use_now).pack(side="left", padx=4)
        self.message = ttk.Label(self.root, foreground="#b00020", padding=(8, 2))
        self.message.pack(fill="x")
        grid = ttk.Frame(self.root, padding=8)
        grid.pack(fill="x")
        for i, name in enumerate(("Unix seconds", "Unix milliseconds", "ISO 8601 (UTC)",
                                  "Local", "At offset", "Relative")):
            ttk.Label(grid, text=name, width=18).grid(row=i, column=0, sticky="w")
            var = tk.StringVar()
            ttk.Entry(grid, textvariable=var, state="readonly").grid(row=i, column=1, sticky="ew")
            ttk.Button(grid, text="Copy", width=5,
                       command=lambda v=var: self.copy(v.get())).grid(row=i, column=2)
            self.rows[name] = var
        grid.columnconfigure(1, weight=1)
        ttk.Label(self.root, text="History (double-click to reuse)", padding=(8, 4)).pack(anchor="w")
        self.listbox = tk.Listbox(self.root, height=8)
        self.listbox.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.listbox.bind("<Double-Button-1>", self.reuse)
        for item in self.history:
            self.listbox.insert("end", item)

    def tick(self):
        now = datetime.now(timezone.utc)
        self.clock.config(text="now  %d   %s" % (now.timestamp(), now.strftime("%Y-%m-%d %H:%M:%S UTC")))
        self.root.after(1000, self.tick)

    def copy(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def use_now(self):
        self.entry.delete(0, "end")
        self.entry.insert(0, str(int(datetime.now(timezone.utc).timestamp())))
        self.convert()

    def convert(self, record=True):
        text = self.entry.get()
        try:
            moment = parse_input(text)
            offset = parse_offset(self.offset.get())
        except ValueError as err:
            self.message.config(text=str(err) if text.strip() else "")
            return
        self.message.config(text="")
        for name, value in describe(moment, offset):
            self.rows[name].set(value)
        if record:
            self.remember(text.strip())

    def remember(self, text):
        if text in self.history:
            self.history.remove(text)
        self.history.insert(0, text)
        del self.history[HISTORY_MAX:]
        self.listbox.delete(0, "end")
        for item in self.history:
            self.listbox.insert("end", item)
        with open(self.history_path, "w") as fh:
            json.dump(self.history, fh)

    def reuse(self, event):
        sel = self.listbox.curselection()
        if sel:
            self.entry.delete(0, "end")
            self.entry.insert(0, self.history[sel[0]])
            self.convert(record=False)


def main():
    root = tk.Tk()
    Epoch(root)
    root.mainloop()


if __name__ == "__main__":
    main()
