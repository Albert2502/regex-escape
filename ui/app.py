"""tkinter front end: a read-only output box and a single-line input box.

All game rules live in ``game.engine``; this module only displays text and
runs the idle-hint timer (``root.after``), which calls ``game.hint()``.
"""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import font as tkfont

from game import content
from game.engine import Game, Message

IDLE_HINT_SECONDS = 40   # post the next hint tier after this long without progress
TICK_MS = 1000           # how often the idle timer is checked

COLORS = {
    "bg": "#16161d",
    "fg": "#d8d8d8",
    "input_bg": "#22222c",
    "echo": "#7f8c9a",
    "hint": "#f2c94c",
    "egg": "#56ccf2",
    "win": "#6fcf97",
    "error": "#eb8a6a",
    "intro": "#bb9af7",
}


class App:
    """The game window. Create with a Tk root, then call ``root.mainloop()``."""

    def __init__(self, root: tk.Tk, game: Game | None = None) -> None:
        self.root = root
        self.game = game or Game()
        self.history: list[str] = []
        self.history_pos = 0
        self._last_progress_time = time.monotonic()
        self._last_progress_count = self.game.progress_count

        root.title(content.TITLE)
        root.configure(bg=COLORS["bg"])
        root.geometry("820x560")
        root.minsize(500, 320)

        mono = tkfont.nametofont("TkFixedFont").copy()
        mono.configure(size=12)

        frame = tk.Frame(root, bg=COLORS["bg"])
        frame.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side="right", fill="y")
        self.output = tk.Text(
            frame, wrap="word", state="disabled", font=mono, bg=COLORS["bg"], fg=COLORS["fg"],
            relief="flat", padx=8, pady=8, highlightthickness=0, cursor="arrow",
            yscrollcommand=scrollbar.set,
        )
        self.output.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.output.yview)
        for kind in ("echo", "hint", "egg", "win", "error", "intro"):
            self.output.tag_configure(kind, foreground=COLORS[kind])

        self.entry = tk.Entry(
            root, font=mono, bg=COLORS["input_bg"], fg=COLORS["fg"],
            insertbackground=COLORS["fg"], relief="flat", highlightthickness=1,
            highlightcolor=COLORS["hint"], highlightbackground=COLORS["input_bg"],
        )
        self.entry.pack(fill="x", padx=10, pady=(4, 10), ipady=6)
        self.entry.bind("<Return>", self.on_submit)
        self.entry.bind("<Up>", lambda e: self.on_history(-1))
        self.entry.bind("<Down>", lambda e: self.on_history(+1))
        # Keep focus in the input box even if the user clicks the output.
        self.output.bind("<Button-1>", lambda e: (self.entry.focus_set(), "break")[1])
        self.entry.focus_set()

        self.write(content.INTRO, "intro")
        self.write(content.INTRO_REMINDER, "hint")
        self.root.after(TICK_MS, self._tick)

    # ---------------------------------------------------------------- output

    def write(self, text: str, kind: str = "normal") -> None:
        """Append ``text`` to the output box with the color for ``kind``."""
        self.output.configure(state="normal")
        tags = () if kind == "normal" else (kind,)
        self.output.insert("end", text + "\n\n", tags)
        self.output.configure(state="disabled")
        self.output.see("end")

    def show(self, messages: list[Message]) -> None:
        for message in messages:
            self.write(message.text, message.kind)

    # ---------------------------------------------------------------- input

    def on_submit(self, event: tk.Event | None = None) -> str:
        text = self.entry.get()
        self.entry.delete(0, "end")
        if not text.strip():
            return "break"  # empty input: do nothing at all
        self.history.append(text)
        self.history_pos = len(self.history)
        self.write("> " + text.strip(), "echo")
        self.show(self.game.respond(text))
        self._check_progress()
        if self.game.finished:
            self.entry.configure(state="disabled")
        elif self.game.quit_requested:
            self.entry.configure(state="disabled")
            self.root.after(1500, self.root.destroy)
        return "break"

    def on_history(self, step: int) -> str:
        if not self.history:
            return "break"
        self.history_pos = max(0, min(len(self.history), self.history_pos + step))
        self.entry.delete(0, "end")
        if self.history_pos < len(self.history):
            self.entry.insert(0, self.history[self.history_pos])
        return "break"

    # ---------------------------------------------------------------- idle hints

    def _check_progress(self) -> None:
        if self.game.progress_count != self._last_progress_count:
            self._last_progress_count = self.game.progress_count
            self._last_progress_time = time.monotonic()

    def _tick(self) -> None:
        if self.game.finished or self.game.quit_requested:
            return
        self._check_progress()
        idle = time.monotonic() - self._last_progress_time
        if idle >= IDLE_HINT_SECONDS and not self.game.hints_exhausted:
            self.write(self.game.hint(), "hint")
            self._last_progress_time = time.monotonic()  # wait another 40 s for the next tier
        self.root.after(TICK_MS, self._tick)


def run() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    run()
