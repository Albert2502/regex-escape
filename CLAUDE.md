# CLAUDE.md: "Regex Escape: 3 AM in the Lab" (PrT regex text adventure)

## What this project is

University project for **Programarea translatoarelor (PrT)**. Official requirements:

- At least **5 regular expressions** that analyze textual content and extract useful information.
- Interaction through a CLI, an interactive menu, or a GUI (desktop/web).
- **Usage (and install) instructions** in a `*.docx`, `*.pdf` or Markdown file (we use `README.md`).
- **Bonus** for creativity and for regexes that handle **edge cases**.
- Students may propose their own project instead of picking from the list. Ours is a **text adventure whose command parser is built on regular expressions**.

Python is the language (we used Flex in the lab and do NOT want anything to do with it). Standard library only, no pip installs, so the professor can run it with a plain `python main.py`.

## The pitch

A tiny, funny, 3-5 minute text adventure. The player types natural-language commands; regexes turn them into structured actions (verb, object, target, code). The game guides stuck players with a staged hint system. The tone is light and a bit nerdy, aimed at a PrT professor who will appreciate in-jokes.

## Story

The player is a student who fell asleep at their desk in the university lab while finishing the PrT project. They wake up at **3:00 AM**. The lab door is electronically locked, the laptop is dead, and the project is due at **8:00 AM**. Goal: **submit the project and get out.**

### Puzzle chain (the "golden path")

| Stage | Name | Player does | Result |
|---|---|---|---|
| 0 | `WAKE_UP` | Looks around (`look`, `look around`) | Room description: desk, laptop (dead), cold coffee mug, backpack under the desk, locked door |
| 1 | `FIND_CHARGER` | `look under desk` -> `take backpack` / `open backpack` -> `take charger` | Charger added to inventory |
| 2 | `POWER_LAPTOP` | `use charger on laptop` (or `plug charger into laptop`) | Laptop boots, shows a login prompt |
| 3 | `LOGIN` | Reads the sticky note on the monitor ("password: the tool you love to hate") and types `password flex` / `type flex on laptop` / `login flex` | Logged in; the desktop shows `submit_project` |
| 4 | `SUBMIT` | `submit project` / `use laptop` / `upload project` | Portal confirms; shows a **4-digit exit code** (`7316`) |
| 5 | `ESCAPE` | `enter 7316 on door` (also `type 7316 into keypad`, `7 3 1 6`, etc.) | Door unlocks, sunrise ending, final "time taken / hints used" summary |

Notes:
- Stages 1-3 must be completed in order, but commands should be accepted whenever they make sense (looking at the laptop early should say it's dead, not "unknown command").
- Trying a later step too early gives a **specific, funny failure message**, never a generic error. Example: `enter 1234 on door` before stage 5 -> "The keypad blinks red. You don't even know the code yet."
- Total playtime target: **3-5 minutes** for a first-time player.

## Hint system (important)

The game is always in exactly one stage (see table). Each stage has **three hint tiers**: nudge, clearer, direct.

- `hint` command -> next tier for the current stage (cap at tier 3; reset tiers when the stage advances).
- **Idle hint:** if the player makes no progress for ~40 seconds, the game posts the next tier automatically (use `root.after` in tkinter; keep this logic in the UI layer and call `game.hint()`).
- **Confusion hint:** after 3 consecutive unrecognized commands, post a nudge automatically.
- Hints are styled differently in the output (e.g. prefixed with `[hint]` or colored) and counted for the end-of-game summary.
- Example, stage 1: tier 1 "Your backpack isn't on the desk...", tier 2 "Have you looked *under* things?", tier 3 "Try: look under desk".

## Regex requirements (this is the graded part)

The parser lives in `game/parser.py` and must expose **named, documented, individually tested patterns**. Aim for 8-10 (minimum 5 required). Planned inventory:

1. **Filler/normalization**: lowercase, strip punctuation, drop politeness/articles (`please`, `could you`, `the`, `my`, `a`). Input "Please could you TAKE the charger??" must parse like `take charger`.
2. **Take verbs with synonyms**: `take|grab|pick up|get|collect` + object.
3. **Look/examine**: `look (at|under|in|inside|around)?` + optional object; also `examine|inspect|check|read` + object.
4. **Use X on Y**: `use X on Y`, `plug X into Y`, `connect X to Y`, `put X in Y`; capture both groups.
5. **Enter code**: `(enter|type|input|punch|dial) <digits> (on|into|in) (the)? (door|keypad|lock)`; digits may be spaced or hyphenated (`7 3 1 6`, `7-3-1-6`); reject codes that aren't exactly 4 digits with a helpful message.
6. **Login/password**: `(login|log in|password|type|enter) <word> (on|into)? (laptop|computer|pc)?`, where the secret word is case-insensitive.
7. **Submit/upload project**: `(submit|upload|send|hand in) (the|my)? (project|work|homework)`.
8. **Open/unlock**: `open|unlock` + object.
9. **Meta commands**: `hint|help|inventory|i|remember|time|score|quit` with anchors so `hinted at` doesn't match `hint`.
10. **Easter-egg patterns**: see below (keep them in a separate table so the core grammar stays clean).

Edge cases to handle and TEST (bonus points):
- Extra whitespace, mixed case, trailing punctuation, tabs.
- Articles and politeness words anywhere in the sentence.
- Word boundaries (`getting` must not match `get`; `door` vs `doorstep`).
- Digit variants for the exit code (spaced, hyphenated, with words like "code").
- Multi-word objects (`pick up the sticky note`, `look under the coffee mug`).
- Optional typo tolerance for key nouns (`chrager` -> `charger`) using `difflib` as a fallback after regex fails (document that this is a fallback, not a replacement for the regexes).
- Empty input does nothing (no crash, no hint spam).
- Very long input (>500 chars) is rejected politely.

## Easter eggs (the fun part)

All easter eggs live in `game/easter_eggs.py` as a table of `(compiled_regex, response)` so they are easy to extend. Keep responses short, dry and funny.

**The sticky note under the cold coffee mug** (find it with `look under mug`, `lift mug`, `take mug`, `drink coffee`, ...). It is a *second* note, separate from the password note on the monitor. Suggested text (pun on deadlines/time, feel free to improve):

> "Finish the project in time. Time flies like an arrow; fruit flies like a banana; your deadline flies like a Boeing at 8:00 AM. -- Past You"

Alternative backup pun: "Don't let this project become a segmentation fault in your GPA."

**`remember` command**: a "memory" journal that recalls clues the player has found so far (sticky note text, charger found, code seen). Also supports funny variants:
- `remember` -> lists clues found; if none: "You remember... absolutely nothing. It's 3 AM."
- `remember me` -> "You are a student. You are tired. You have a deadline. That's all the memory you need."
- `remember the alamo` -> "Wrong game."
- `remember to submit` -> works as a gentle nudge toward the SUBMIT stage (counts as a hint).

**Other easter eggs** (non-exhaustive, add more if they fit):
- `xyzzy` -> "Nothing happens. (Wrong game, but nice try.)"
- `sudo <anything>` -> "You are not in the sudoers file. This incident will be reported."
- `rm -rf /` -> "The lab sysadmin materializes behind you. 'No.'"
- `flex` typed at the wrong time -> "You hear a faint, traumatic echo of lab 3. Please don't say that word."
- `lex` / `yacc` / `bison` -> "Wrong course. Wrong decade."
- `regex` / `regular expression` -> "Now you have two problems."
- `42` -> "The answer to life, the universe and everything. Not to the door, sadly."
- `hello world` -> "Hello, world. The world does not answer. It's 3 AM."
- `sleep` / `nap` -> "You've done enough of that. That's literally how you got here."
- `drink coffee` -> "Cold, bitter, 11 hours old. You feel... slightly worse and slightly more awake."
- `dance` -> "You dance. A lone security camera watches. It does not judge. (It does.)"
- `ls` / `cd ..` -> "This is a text adventure, not a shell. (Though the lab does have one.)"
- `time` -> shows the in-game clock ("It is 3:07 AM. 4h 53m until the deadline."), derived from real elapsed time, scaled.
- `score` -> funny rating based on commands used and hints taken.
- `credits` -> team names, course, professor's name (placeholder), "Powered by re.compile".
- `kick door` / `break door` -> "The door has seen worse. Your toe has not."
- Typing the exit code **before** finding it -> keypad refuses, with a joke about lucky guesses.

## Architecture

```
prt-text-adventure/
├── CLAUDE.md
├── README.md                # installation + usage + regex documentation (required by the assignment)
├── main.py                  # entry point, launches the tkinter UI
├── game/
│   ├── __init__.py
│   ├── engine.py            # Game class: stages, inventory, journal, hints, win condition. NO UI imports.
│   ├── parser.py            # all regex patterns + parse(text) -> Command dataclass
│   ├── easter_eggs.py       # regex -> response table
│   └── content.py           # all story text, hints per stage/tier, room descriptions (easy to proofread)
├── ui/
│   └── app.py               # tkinter: read-only output box + single-line input box
└── tests/
    ├── test_parser.py       # one test per regex, including edge cases
    ├── test_engine.py       # the golden path + wrong-order paths
    └── test_easter_eggs.py
```

Design rules:
- **Strict separation**: `game/` never imports `tkinter`. The UI calls `game.handle(text) -> str` and `game.hint() -> str`. This keeps everything testable without a display.
- The parser returns a small `Command` dataclass (`verb`, `obj`, `target`, `code`, `raw`). The engine only reacts to `Command`s, never to raw strings.
- All story text lives in `content.py` so wording can be changed without touching logic.
- Python 3.10+, type hints, docstrings on every regex explaining *what it matches and why it is written that way*. Use `re.VERBOSE` with comments for the longer patterns; the professor will read these.
- Compile every pattern once at module import (`re.compile`) and give each a constant name like `RE_TAKE`, `RE_USE_ON`, `RE_ENTER_CODE`.

## UI spec (keep it dead simple)

- Window title: "3 AM in the Lab".
- **Two text boxes only**: a read-only scrolling `Text` widget for game output (top), and a single-line `Entry` for input (bottom). Enter submits. Focus stays in the input box.
- Dark background, monospace font, subtle color for hints (e.g. yellow) and easter eggs (e.g. cyan). Colors via tkinter text tags, nothing fancy.
- Intro text on launch, plus a one-line reminder of `hint` and `help`.
- Up/Down arrows cycle through previous commands (small nice-to-have).
- On win: print the ending, the stats (time taken, hints used, commands used), and disable the input.

## Commands for development

```bash
python main.py                # play
python -m pytest -q           # run tests (pytest is OK as a dev dependency; also keep unittest-compatible tests if easy)
python -m game.engine         # optional: tiny headless CLI loop for quick manual testing without tkinter
```

## How to work on this (for Claude Code)

1. Start by confirming the plan in one short message, then **build the headless core first** (`parser.py`, `engine.py`, `content.py`) with tests, then the UI, then easter eggs, then the README.
2. Write the parser tests **before or together with** the regexes, especially edge cases. Run the tests after each change.
3. Play the golden path end to end via a test (`test_engine.py::test_golden_path`) and via the headless loop before touching the UI.
4. Keep commits small and meaningful. Do not add dependencies beyond the standard library (pytest only for tests).
5. Write the README for a reader who has never seen the project: what it is, requirements (Python 3.10+, tkinter), how to run, full command list, hint behavior, and a **table of every regex with an example match and the edge cases it covers**. This table is what shows the professor the regex work.
6. Do not spoil easter eggs in the README beyond a vague "there are some hidden surprises" line.

## Definition of done

- A new player can finish the game in 3-5 minutes with the hint system's help.
- At least 8 documented regexes, each with tests, including edge cases.
- Golden path test passes; wrong-order commands give specific funny responses.
- Idle hints (~40 s) and confusion hints (3 misses) work.
- At least 10 easter eggs, including the sticky note under the mug and the `remember` command.
- `README.md` with install/usage instructions and the regex table.
- Runs with only the standard library on Python 3.10+.
