"""Game engine for "3 AM in the Lab": stages, inventory, journal, hints, win.

The engine never imports tkinter. A UI talks to it through two calls:

* :meth:`Game.handle` / :meth:`Game.respond` -- process one line of input.
* :meth:`Game.hint` -- produce the next hint tier for the current stage.

Run ``python -m game.engine`` for a tiny headless CLI.
"""

from __future__ import annotations

import enum
import random
import time
from dataclasses import dataclass
from typing import Callable

from . import content
from .easter_eggs import match_easter_egg
from .parser import Command, extract_code, memory_topic, normalize, parse


class Stage(enum.IntEnum):
    """The golden path. The current stage is derived from the game flags."""

    WAKE_UP = 0
    FIND_CHARGER = 1
    POWER_LAPTOP = 2
    LOGIN = 3
    SUBMIT = 4
    ESCAPE = 5
    DONE = 6


@dataclass(frozen=True)
class Message:
    """One block of output. ``kind`` lets the UI pick a color.

    Kinds: ``normal``, ``hint``, ``egg``, ``win``, ``error``.
    """

    text: str
    kind: str = "normal"


DOOR_NOUNS = {"door", "keypad"}
LAPTOP_NOUNS = {"laptop", "monitor"}
UNDER_PREPS = {"under", "underneath", "beneath", "below"}
INSIDE_PREPS = {"in", "inside", "into"}
FIXED_NOUNS = {"desk", "door", "keypad", "window", "whiteboard", "clock", "camera",
               "monitor", "floor", "ceiling", "room", "chair"}


class Game:
    """All game state plus the rules that change it."""

    CONFUSION_LIMIT = 3  # consecutive unknown commands before an automatic nudge

    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 rng: random.Random | None = None) -> None:
        self._clock = clock
        self._rng = rng or random.Random()
        self.start_time = clock()

        # Puzzle flags (the stage is derived from these).
        self.seen_room = False
        self.backpack_found = False
        self.backpack_open = False
        self.has_charger = False
        self.laptop_on = False
        self.logged_in = False
        self.submitted = False
        self.escaped = False
        # Side flags.
        self.note_read = False
        self.mug_note_found = False
        self.coffee_drunk = False
        self.quit_requested = False

        self.journal: list[str] = []
        self.hints_used = 0
        self.commands_used = 0
        self.end_time: float | None = None
        self._misses = 0
        self._hint_stage = Stage.WAKE_UP
        self._hint_tier = 0
        self.progress_count = 0  # increments whenever the stage advances

    # ------------------------------------------------------------------ state

    @property
    def stage(self) -> Stage:
        if self.escaped:
            return Stage.DONE
        if self.submitted:
            return Stage.ESCAPE
        if self.logged_in:
            return Stage.SUBMIT
        if self.laptop_on:
            return Stage.LOGIN
        if self.has_charger:
            return Stage.POWER_LAPTOP
        if self.seen_room:
            return Stage.FIND_CHARGER
        return Stage.WAKE_UP

    @property
    def finished(self) -> bool:
        return self.escaped

    @property
    def hint_tier(self) -> int:
        """Hint tier already shown for the current stage (0-3)."""
        return self._hint_tier if self._hint_stage == self.stage else 0

    @property
    def hints_exhausted(self) -> bool:
        """True once all three tiers of the current stage have been shown."""
        return self.hint_tier >= 3

    def elapsed(self) -> float:
        end = self.end_time if self.end_time is not None else self._clock()
        return max(0.0, end - self.start_time)

    def game_minutes(self) -> int:
        """Minutes since 3:00 AM on the in-game clock."""
        return int(self.elapsed() * content.GAME_SECONDS_PER_REAL_SECOND // 60)

    def clock_string(self) -> str:
        total = content.START_HOUR * 60 + self.game_minutes()
        h, m = divmod(total, 60)
        h %= 24
        suffix = "AM" if h < 12 else "PM"
        return f"{(h % 12) or 12}:{m:02d} {suffix}"

    def rating(self) -> str:
        return next(title for limit, title in content.RATINGS if self.hints_used <= limit)

    def _remember(self, key: str) -> None:
        clue = content.JOURNAL[key]
        if clue not in self.journal:
            self.journal.append(clue)

    # ------------------------------------------------------------------ public API

    def handle(self, text: str) -> str:
        """Process one line of input and return the full response as text."""
        return "\n".join(m.text for m in self.respond(text))

    def respond(self, text: str) -> list[Message]:
        """Process one line of input and return styled output blocks."""
        cmd = parse(text)
        if cmd.verb == "empty":
            return []
        if self.finished:
            return [Message(content.ALREADY_WON)]
        self.commands_used += 1
        if cmd.verb == "too_long":
            return [Message(content.TOO_LONG, "error")]

        before = self.stage
        # Stage-dependent shortcut: a bare 'flex' at the login prompt IS the password.
        # Anywhere else, 'flex' falls through to the easter-egg table.
        if before == Stage.LOGIN and normalize(text) == content.PASSWORD:
            cmd = Command("login", code=content.PASSWORD, raw=text, pattern="bare_password")
        else:
            egg = match_easter_egg(text)
            if egg is not None:
                self._misses = 0
                return [Message(egg, "egg")]

        messages = self._dispatch(cmd)

        if cmd.verb == "unknown":
            self._misses += 1
            if self._misses >= self.CONFUSION_LIMIT:
                self._misses = 0
                messages.append(Message(self.hint(), "hint"))
        else:
            self._misses = 0

        if self.stage != before:
            self.progress_count += 1
        return messages

    def hint(self) -> str:
        """Return the next hint tier for the current stage (capped at tier 3)."""
        stage = self.stage
        if stage != self._hint_stage:
            self._hint_stage = stage
            self._hint_tier = 0
        self._hint_tier = min(self._hint_tier + 1, 3)
        if stage != Stage.DONE:
            self.hints_used += 1
        text = content.HINTS[stage.name][self._hint_tier - 1]
        if text is None:  # FIND_CHARGER tier 3 depends on the sub-step
            text = content.DIRECT_FIND_CHARGER[self._find_charger_step()]
        return f"[hint {self._hint_tier}/3] {text}"

    def _find_charger_step(self) -> str:
        if not self.backpack_found:
            return "find_backpack"
        if not self.backpack_open:
            return "open_backpack"
        return "take_charger"

    # ------------------------------------------------------------------ dispatch

    def _dispatch(self, cmd: Command) -> list[Message]:
        handler = getattr(self, f"_do_{cmd.verb}", None)
        if handler is None:
            return [Message(self._unknown(cmd), "error")]
        result = handler(cmd)
        if isinstance(result, Message):
            return [result]
        if isinstance(result, list):
            return result
        return [Message(result)]

    def _unknown(self, cmd: Command) -> str:
        word = normalize(cmd.raw).split(" ")[0] or cmd.raw.strip()
        return self._rng.choice(content.UNKNOWN).format(word=word)

    # ------------------------------------------------------------------ meta

    def _do_hint(self, cmd: Command) -> Message:
        return Message(self.hint(), "hint")

    def _do_help(self, cmd: Command) -> str:
        return content.HELP

    def _do_inventory(self, cmd: Command) -> str:
        items = []
        if self.has_charger:
            items.append("a laptop charger")
        if self.mug_note_found:
            items.append("a coffee-stained sticky note")
        if not items:
            return content.INVENTORY_EMPTY
        return content.INVENTORY.format(items=", ".join(items))

    def _do_time(self, cmd: Command) -> str:
        left = content.DEADLINE_HOUR * 60 - (content.START_HOUR * 60 + self.game_minutes())
        if left >= 0:
            left_text = content.TIME_LEFT.format(h=left // 60, m=left % 60)
        else:
            left_text = content.TIME_LATE.format(m=-left)
        return content.TIME.format(time=self.clock_string(), left=left_text)

    def _do_score(self, cmd: Command) -> str:
        return content.SCORE.format(commands=self.commands_used, hints=self.hints_used,
                                    rating=self.rating())

    def _do_quit(self, cmd: Command) -> str:
        self.quit_requested = True
        return content.QUIT

    def _do_credits(self, cmd: Command) -> str:
        return content.CREDITS

    def _do_remember(self, cmd: Command) -> Message | str:
        what = cmd.obj
        if what is None:
            if not self.journal:
                return content.REMEMBER["nothing"]
            lines = [content.REMEMBER["header"]] + [f"  - {c}" for c in self.journal]
            return "\n".join(lines)
        # 'remember to submit' -> reuse the submit regex on the rest of the sentence.
        rest = what[3:] if what.startswith("to ") else what
        if parse(rest).verb == "submit":
            if self.submitted:
                return content.REMEMBER["submit_done"]
            self.hints_used += 1
            key = "submit_now" if self.logged_in else "submit_early"
            return Message("[hint] " + content.REMEMBER[key], "hint")
        # 'remember code', 'remember the password', 'remember where the charger was' ...
        topic = memory_topic(what)
        if topic in content.REMEMBER_TOPICS:
            clues = [content.JOURNAL[k] for k in content.REMEMBER_TOPICS[topic]
                     if content.JOURNAL[k] in self.journal]
            if not clues:
                return content.REMEMBER["not_yet"].format(topic=topic.replace("_", " "))
            return "\n".join([content.REMEMBER["header"]] + [f"  - {c}" for c in clues])
        return content.REMEMBER["other"].format(what=what)

    # ------------------------------------------------------------------ looking

    def _room(self) -> str:
        if self.submitted:
            laptop = "submitted"
        elif self.logged_in:
            laptop = "desktop"
        elif self.laptop_on:
            laptop = "login"
        else:
            laptop = "dead"
        if not self.backpack_found:
            backpack = "missing"
        elif not self.backpack_open:
            backpack = "found"
        else:
            backpack = "empty" if self.has_charger else "open"
        keypad = "known" if self.submitted else "locked"
        return content.ROOM.format(laptop=content.ROOM_LAPTOP[laptop],
                                   backpack=content.ROOM_BACKPACK[backpack],
                                   keypad=content.ROOM_KEYPAD[keypad])

    def _describe(self, obj: str) -> str:
        d = content.DESCRIBE
        if obj == "room":
            return self._room()
        if obj == "desk":
            return d["desk_after"] if self.backpack_found else d["desk"]
        if obj == "laptop":
            if self.submitted:
                return d["laptop_submitted"]
            if self.logged_in:
                return d["laptop_desktop"]
            if self.laptop_on:
                return d["laptop_login"]
            return d["laptop_dead"]
        if obj == "note":
            self.note_read = True
            self._remember("note")
            return d["note"]
        if obj == "mug_note":
            if not self.mug_note_found:
                return "You only see one note, on the monitor. (Then again, mugs keep secrets.)"
            return d["mug_note"]
        if obj == "mug":
            return d["mug_after"] if self.mug_note_found else d["mug"]
        if obj == "backpack":
            if not self.backpack_found:
                return d["backpack_missing"]
            if not self.backpack_open:
                return d["backpack_closed"]
            return d["backpack_empty"] if self.has_charger else d["backpack_open"]
        if obj == "charger":
            if self.has_charger or self.backpack_open:
                return d["charger"]
            return d["charger_unknown"]
        if obj == "project":
            if self.submitted:
                return "Submitted. Out of your hands. Into the professor's."
            return d["project"]
        if obj == "clock":
            return d["clock"].format(time=self.clock_string())
        if obj == "keypad" and self.submitted:
            return d["keypad"] + " You know the code: " + content.EXIT_CODE + "."
        if obj in d:
            return d[obj]
        return content.UNKNOWN_OBJECT.format(obj=obj)

    def _do_look(self, cmd: Command) -> str:
        self.seen_room = True
        prep, obj = cmd.prep, cmd.obj
        if obj is None:
            if prep in (None, "around", "at"):
                return self._room()
            return content.WHAT_OBJECT.format(verb=f"Look {prep}")
        if prep in UNDER_PREPS:
            return self._look_under(obj)
        if prep in INSIDE_PREPS:
            if obj == "backpack":
                return self._open_backpack()
            if obj == "mug":
                return "Cold coffee with a thin film on top. It stares back at you."
        return self._describe(obj)

    def _do_examine(self, cmd: Command) -> str:
        return self._do_look(cmd)

    def _look_under(self, obj: str) -> str:
        if obj == "desk":
            if self.backpack_found:
                return content.LOOK_UNDER["desk_again"]
            self.backpack_found = True
            self._remember("backpack")
            return content.LOOK_UNDER["desk"]
        if obj in ("mug", "mug_note"):
            return self._reveal_mug_note(content.MOVE["mug"])
        if obj in content.LOOK_UNDER:
            return content.LOOK_UNDER[obj]
        if obj not in content.DESCRIBE and obj not in ("backpack", "charger", "note", "project"):
            return content.UNKNOWN_OBJECT.format(obj=obj)
        return content.LOOK_UNDER["default"]

    def _reveal_mug_note(self, intro: str) -> str:
        if self.mug_note_found:
            return content.MOVE["mug_again"] + "\n" + content.DESCRIBE["mug_note"]
        self.mug_note_found = True
        self._remember("mug_note")
        return intro + "\n" + content.DESCRIBE["mug_note"]

    # ------------------------------------------------------------------ taking / opening

    def _do_take(self, cmd: Command) -> str:
        obj, t = cmd.obj, content.TAKE
        if obj is None:
            return content.WHAT_OBJECT.format(verb="Take")
        if obj == "charger":
            if self.has_charger:
                return t["charger_have"]
            if self.backpack_open:
                self.has_charger = True
                self._remember("charger")
                return t["charger"]
            if self.backpack_found:
                return t["charger_in_closed_bag"]
            return content.DESCRIBE["charger_unknown"]
        if obj == "backpack":
            if not self.backpack_found:
                return t["backpack_missing"]
            return t["backpack"] if not self.backpack_open else self._describe("backpack")
        if obj == "laptop":
            return t["laptop_on"] if self.laptop_on else t["laptop"]
        if obj in ("mug", "mug_note"):
            return self._reveal_mug_note(content.MOVE["mug"])
        if obj == "note":
            self.note_read = True
            self._remember("note")
            return t["note"]
        if obj == "project":
            return t["project"]
        if obj in FIXED_NOUNS:
            return t["fixed"].format(obj=obj)
        if obj in content.DESCRIBE:
            return t["default"]
        return content.UNKNOWN_OBJECT.format(obj=obj)

    def _open_backpack(self) -> str:
        o = content.OPEN
        if not self.backpack_found:
            return o["backpack_missing"]
        if self.backpack_open:
            return o["backpack_empty"] if self.has_charger else o["backpack_open"]
        self.backpack_open = True
        return o["backpack"]

    def _do_open(self, cmd: Command) -> str | list[Message]:
        obj, o = cmd.obj, content.OPEN
        if obj is None:
            return content.WHAT_OBJECT.format(verb="Open")
        if obj == "backpack":
            return self._open_backpack()
        if obj in DOOR_NOUNS:
            code = extract_code(cmd.target)
            if code:  # 'unlock door with code 7316'
                verb = "enter_code" if len(code) == 4 else "bad_code"
                return self._dispatch(Command(verb, target="door", code=code, raw=cmd.raw))
            return o["door"]
        if obj == "laptop":
            return o["laptop_on"] if self.laptop_on else o["laptop_dead"]
        if obj in o:
            return o[obj]
        if obj in content.DESCRIBE or obj in ("note", "mug_note", "charger"):
            return o["default"]
        return content.UNKNOWN_OBJECT.format(obj=obj)

    # ------------------------------------------------------------------ using

    def _power_laptop(self) -> str:
        if self.laptop_on:
            return content.POWER["already"]
        if not self.has_charger:
            return content.POWER["no_charger"]
        self.laptop_on = True
        self._remember("laptop")
        return content.POWER["ok"]

    def _do_use(self, cmd: Command) -> str | list[Message]:
        obj, target = cmd.obj, cmd.target
        if obj is None:
            return content.WHAT_OBJECT.format(verb="Use")
        pair = {obj, target}
        if "charger" in pair and (target is None or pair <= {"charger", "laptop", "monitor"}):
            return self._power_laptop()
        if obj == "laptop" and target is None:
            if not self.laptop_on:
                return content.USE["laptop_dead"]
            if not self.logged_in:
                return content.USE["laptop_login"]
            if not self.submitted:
                return self._do_submit(cmd)
            return content.USE["laptop_done"]
        if obj in DOOR_NOUNS and target is None:
            return content.USE["keypad"]
        if obj == "mug" and target is None:
            return self._do_drink(cmd)
        if obj in ("note", "mug_note") and target is None:
            return self._describe(obj)
        if obj == "backpack" and target is None:
            return self._open_backpack()
        if obj not in content.DESCRIBE and obj not in ("note", "mug_note", "charger", "backpack"):
            return content.UNKNOWN_OBJECT.format(obj=obj)
        return content.USE["default"].format(obj=obj, target=f" on the {target}" if target else "")

    def _do_charge(self, cmd: Command) -> str:
        if cmd.obj in ("laptop", "charger", "monitor"):
            return self._power_laptop()
        if cmd.obj == "me":
            return "You'd need about 14 hours of sleep for that."
        return f"You can't charge the {cmd.obj}."

    # ------------------------------------------------------------------ login / submit / code

    def _do_login(self, cmd: Command) -> str:
        word, target, lg = cmd.code, cmd.target, content.LOGIN
        if target is not None and target not in LAPTOP_NOUNS:
            if target in DOOR_NOUNS:
                return lg["wrong_target_door"]
            return lg["wrong_target"].format(obj=target)
        if not self.laptop_on:
            return lg["dead_flex"] if word == content.PASSWORD else lg["dead"]
        if self.logged_in:
            return lg["already"]
        if not word:
            return lg["empty"]
        if word == content.PASSWORD:
            self.logged_in = True
            self._remember("login")
            return lg["ok"]
        if word in content.WRONG_TOOL_PASSWORDS:
            return lg["wrong_tool"]
        if word in content.WEAK_PASSWORDS:
            return lg["wrong_weak"]
        return lg["wrong"] if self.note_read else lg["wrong_no_note"]

    def _do_submit(self, cmd: Command) -> str:
        s = content.SUBMIT
        if not self.laptop_on:
            return s["dead"]
        if not self.logged_in:
            return s["locked"]
        if self.submitted:
            return s["already"]
        self.submitted = True
        self._remember("code")
        return s["ok"].format(time=self.clock_string())

    def _check_code_target(self, cmd: Command) -> str | None:
        if cmd.target is None or cmd.target in DOOR_NOUNS:
            return None
        if cmd.target in LAPTOP_NOUNS:  # digits typed into the laptop = password attempt
            return self._do_login(Command("login", code=cmd.code, raw=cmd.raw))
        return content.CODE["wrong_target"].format(obj=cmd.target)

    def _do_bad_code(self, cmd: Command) -> str:
        return self._check_code_target(cmd) or content.CODE["bad_length"].format(n=len(cmd.code or ""))

    def _do_enter_code(self, cmd: Command) -> str | list[Message]:
        redirect = self._check_code_target(cmd)
        if redirect:
            return redirect
        if not self.submitted:
            return content.CODE["lucky_guess"] if cmd.code == content.EXIT_CODE else content.CODE["unknown"]
        if cmd.code != content.EXIT_CODE:
            return content.CODE["wrong"]
        return Message(self._win(), "win")

    def _win(self) -> str:
        self.escaped = True
        self.end_time = self._clock()
        secs = int(self.elapsed())
        return content.WIN.format(real_time=f"{secs // 60}m {secs % 60:02d}s",
                                  game_time=self.clock_string(), hints=self.hints_used,
                                  commands=self.commands_used, rating=self.rating())

    # ------------------------------------------------------------------ misc verbs

    def _do_drink(self, cmd: Command) -> str:
        if cmd.obj not in ("mug", None):
            return content.DRINK["default"]
        if self.coffee_drunk:
            return content.DRINK["again"]
        self.coffee_drunk = True
        if self.mug_note_found:
            return content.DRINK["first"].split("\n")[0]
        return self._reveal_mug_note(content.DRINK["first"])

    def _do_move(self, cmd: Command) -> str:
        obj = cmd.obj
        if obj in ("mug", "mug_note"):
            return self._reveal_mug_note(content.MOVE["mug"])
        if obj in DOOR_NOUNS:
            return content.MOVE["door"]
        if obj in ("desk", "chair"):
            return content.MOVE[obj]
        if obj not in content.DESCRIBE and obj not in ("note", "charger", "backpack"):
            return content.UNKNOWN_OBJECT.format(obj=obj)
        return content.MOVE["default"].format(obj=obj)

    def _do_go(self, cmd: Command) -> str:
        if cmd.obj == "window":
            return content.GO["window"]
        if cmd.obj in (None, "door", "keypad", "room"):
            return content.GO["door"]
        return content.GO["default"]


# ----------------------------------------------------------------------------
# Headless CLI: python -m game.engine
# ----------------------------------------------------------------------------

def run_cli() -> None:
    """Play in the terminal (no tkinter needed). Idle hints are UI-only."""
    game = Game()
    print(content.INTRO)
    print(content.INTRO_REMINDER)
    while not game.finished and not game.quit_requested:
        try:
            line = input("\n> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        output = game.handle(line)
        if output:
            print(output)


if __name__ == "__main__":
    run_cli()
