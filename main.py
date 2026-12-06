"""Entry point for "3 AM in the Lab".

    python main.py          # tkinter window
    python main.py --cli    # play in the terminal instead

If tkinter is not installed, or there is no display, the game falls back to
the terminal version automatically.
"""

from __future__ import annotations

import sys


def main() -> None:
    if "--cli" not in sys.argv[1:]:
        try:
            import tkinter  # noqa: F401
            from ui.app import run
        except ImportError:
            print("(tkinter is not available, starting the terminal version)\n")
        else:
            try:
                run()
                return
            except tkinter.TclError as exc:  # e.g. no display available
                print(f"(Could not open a window: {exc}; starting the terminal version)\n")

    from game.engine import run_cli
    run_cli()


if __name__ == "__main__":
    main()
