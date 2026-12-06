# 3 AM in the Lab: a regex-powered text adventure

A short, funny text adventure (3-5 minutes) made for the **Programarea translatoarelor (PrT)** course.
You type commands in plain English, and a parser built from **regular expressions** turns them
into structured actions (verb, object, target, code).

> You fell asleep in the university lab while finishing your PrT project. It is now **3:00 AM**.
> The door is electronically locked, your laptop is dead, and the project is due at **8:00 AM**.
> Submit the project and get out.

---

## 1. Requirements

- **Python 3.10 or newer**. Only the standard library is used, so there is nothing to `pip install`.
- **tkinter** for the window. It ships with the python.org installers for Windows and macOS.
  On Debian/Ubuntu Linux you may need:
  ```bash
  sudo apt install python3-tk
  ```
  If tkinter is missing, the game starts in the terminal automatically.
- *(Optional, only to run the tests)* `pytest`. The tests also run with the built-in `unittest`.

## 2. Installation

There is nothing to install. Download or clone the folder:

```bash
git clone https://github.com/albert2502/regex-escape.git
```

```bash
cd regex-escape
```

## 3. Running the game

```bash
python main.py
```

This opens the game window. To play in the terminal instead:

```bash
python main.py --cli
```

(or `python -m game.engine`).

### Running the tests

```bash
python -m pytest -q
```

or, without pytest:

```bash
python -m unittest
```

## 4. How to play

Type a command in the box at the bottom and press **Enter**. Use the **Up/Down** arrows to bring
back earlier commands. You can write naturally: politeness words, articles, capital letters
and punctuation are ignored, so `Please could you TAKE the charger??` works the same as
`take charger`.

### Commands

| Command | Examples |
|---|---|
| Look around | `look`, `l`, `look around` |
| Look at / under / inside something | `look at laptop`, `look under desk`, `look inside bag` |
| Examine / read | `examine keypad`, `read the sticky note`, `check under the table` |
| Take | `take`, `grab`, `pick up`, `get`, `collect` + object |
| Open / unlock | `open backpack`, `unzip bag`, `unlock door` |
| Use one thing on another | `use X on Y`, `plug X into Y`, `connect X to Y`, `put X in Y` |
| Power something on | `charge laptop`, `turn on computer` |
| Log in | `password <word>`, `login <word>`, `type <word> on laptop` |
| Submit | `submit project`, `upload homework`, `hand in work`, `run submit_project` |
| Enter a code | `enter <code> on door`, `type 1-2-3-4 into keypad`, or just the digits |
| Drink, move, go | `drink coffee`, `lift mug`, `push door`, `leave` |
| Memory | `remember` lists the clues you have found so far; `remember <thing>` recalls just that (`remember the charger`) |
| Info | `inventory` / `i`, `time`, `score`, `help`, `credits` |
| Hints | `hint` |
| Quit | `quit` |

### Hints

You can't get permanently stuck:

- **`hint`** shows the next hint for your current goal. Each goal has **three tiers**:
  a gentle nudge, a clearer hint, then the exact command. The tiers reset when you make progress.
- **Idle hints**: if you make no progress for about **40 seconds**, the game shows the next tier by itself.
- **Confusion hints**: after **3 commands in a row** that the game doesn't understand, it shows a nudge.
- Hints appear in **yellow** and are counted in your final score.

There are also some hidden surprises. Try things.

---

## 5. The regular expressions (the graded part)

All patterns are in [`game/parser.py`](game/parser.py) (and the hidden-surprise table in
[`game/easter_eggs.py`](game/easter_eggs.py)). Each pattern is compiled once at import time,
has a `RE_` constant name, carries a comment explaining *what it matches and why*, and uses
`re.VERBOSE` with inline comments where it is long.

### How a command is parsed

1. **Normalize**: lowercase, delete apostrophes, replace punctuation with spaces (but keep `-`
   *between digits*), remove filler words, collapse whitespace.
2. **Match the grammar**: try the anchored (`^...$`) patterns below in order. The first match
   wins, and specific patterns come before generic ones.
3. **Canonicalize nouns**: map the captured object to a known noun with the noun-alias regexes
   (`power cable` → `charger`). Only if that fails, a **`difflib` typo fallback** corrects
   words of 4+ letters (`chrager` → `charger`) and tries the regexes again. This fallback runs
   *after* the regexes and does not replace them.
4. The engine only ever sees a `Command(verb, obj, target, code, raw, prep, pattern)` dataclass.

### Regex table

| # | Name | What it matches | Example input → result | Edge cases covered |
|---|---|---|---|---|
| 1 | `RE_FILLER` | politeness words, articles, "I want to"-style preambles | `Please could you TAKE the charger??` → `take charger` | filler **anywhere** in the sentence; `\b` boundaries keep `there`, `theme`, `bag` intact; `I'd like to` / `let's` (after `RE_APOSTROPHE`) |
| 2 | `RE_PUNCT` | punctuation and symbols, **except a hyphen between two digits** (lookbehind + lookahead inside a negative lookahead) | `post-it` → `post it`, but `1-2-3-4` stays | trailing `?!...`, `password: hunter2`, `submit_project` → `submit project` |
| 3 | `RE_WHITESPACE` | runs of spaces / tabs / newlines | `\t  look   AROUND!! ` → `look around` | tabs, leading/trailing spaces |
| 4 | `RE_META` | `hint`, `help`, `inventory`/`i`, `time`, `score`, `quit`, `credits` (one named group each) | `i need a hint` → `hint`; `what time is it?` → `time` | anchored: `hinted at`, `timeline`, `helpful` do **not** match |
| 5 | `RE_REMEMBER` | the memory journal, with optional topic | `remember to submit` → `remember` (obj `to submit`) | `remembering` does not match |
| 5b | `RE_MEMORY_TOPIC` | the topic of `remember <topic>`, searched anywhere in the phrase (`search`, not `match`) | `recall what the code was` → topic `code` | `\b` keeps `encode` and `passwords` out; falls back to the noun regexes (`where the charger was` → `charger`) |
| 6 | `RE_ENTER_CODE` | `(enter\|type\|input\|punch in\|dial\|key in\|press\|try) [code] <digits> [on\|into\|in <target>]` | `type 1-2-3-4 into the keypad` → `enter_code` code `1234` target `keypad` | digits spaced / hyphenated / **spelled out** (`one two three four`); word "code"; wrong length → `bad_code` with a helpful message instead of "unknown" |
| 7 | `RE_BARE_CODE` | digits typed on their own | `1 2 3 4`, `code 1234` → `enter_code` | numerals only (bare `one` is not a code) |
| 8 | `RE_SUBMIT` | `submit\|upload\|send\|hand in\|turn in [project\|work\|homework…] [to <target>]` and `run/open/click submit_project` | `Upload my homework to the portal` → `submit` | `submitted project` does not match; underscore form |
| 9 | `RE_LOGIN` | `(login\|log in\|password\|type\|enter) [password] [is] <word> [on\|into <target>]` | `The password is HUNTER2.` → `login` word `hunter2` | case-insensitive; optional word (`login` alone asks for a password); target captured so `enter hunter2 on door` gets "the door wants a code" |
| 10 | `RE_USE_ON` | `use X on Y`, `plug X into Y`, `connect X to Y`, `put X in Y` | `plug the laptop charger into my dead laptop` → `use` charger → laptop | **lazy** `.+?` object so multi-word objects split at the first linking word |
| 11 | `RE_CHARGE` | `charge`, `turn on`, `boot`, `plug in` + object [`with` tool] | `turn on the computer` → `charge` laptop | optional `with <tool>` |
| 12 | `RE_USE` | single-object `use X` | `use laptop` → `use` laptop | `user laptop` does not match |
| 13 | `RE_TAKE` | `take\|grab\|pick up\|get\|collect…` + object [`from` source] | `pick up the sticky note` → `take` note | `getting`/`takeaway`/`grabbing` do **not** match; `pick charger up`; `take charger from backpack` |
| 14 | `RE_LOOK` | `look [around\|at\|under\|in\|inside\|behind…] [object]` | `look under the coffee mug` → `look` prep `under` obj `mug` | longer prepositions listed first (`underneath` before `under`, `inside` before `in`); `lookout` does not match |
| 15 | `RE_EXAMINE` | `examine\|inspect\|check\|read\|search\|x [prep] object` | `check under the table` → `examine` prep `under` obj `desk` | object required (`read` alone is unknown) |
| 16 | `RE_OPEN` | `open\|unlock\|unzip` + object [`with` tool] | `unlock door with code 1234` → tries code `1234` on the door | combined with `extract_code` |
| 17 | `RE_DRINK`, `RE_GO`, `RE_MOVE` | drinking, movement, moving objects | `move the mug aside`, `walk out of the lab` | trailing particles (`aside`, `away`, `up`) |
| 18 | `RE_CODE_TOKEN` | one digit inside a captured code: a numeral or a number word | `1 - 2 three four` → `1234` | `\b` so `someone` does not yield a `1` |
| 19 | `NOUN_PATTERNS` | one alias regex per object (`charger`, `laptop`, `backpack`, …) | `power cable` → charger, `rucksack` → backpack | ordered specific-first (`laptop charger` is the charger, not the laptop); `doorstep` is **not** `door` |
| 20 | `EASTER_EGGS` | a table of `(regex, response)` for hidden surprises | *(no spoilers)* | anchored so they never steal real commands; matched on both fully and lightly normalized text, for inputs where the symbols are the joke |

### The patterns, one by one

Below are the main patterns as they appear in `game/parser.py` (shortened a little in places).
They are written with `re.VERBOSE`, so spaces inside the pattern are ignored and `#` starts
a comment. The examples use made-up codes and passwords, not the real ones: you will have to
find those yourself.

#### Cleaning up the input

```python
RE_PUNCT = re.compile(r"""
      _                         # underscores become spaces
    | (?! (?<=\d) - (?=\d) )    # ...and so does every symbol,
      [^\w\s]                   # EXCEPT a hyphen with a digit on both sides
""", re.VERBOSE)
```

This turns every punctuation mark into a space. The interesting part is the negative lookahead
`(?! (?<=\d) - (?=\d) )`. Before matching a symbol, it checks "am I a `-` with a digit before
and after me?" and refuses to match if so. That keeps a code like `1-2-3-4` in one piece, while
`post-it` becomes `post it` and `hello?!` becomes `hello`.

```python
RE_FILLER = re.compile(r"""
    \b(?:
        please | pls | kindly | just | now | then ...
      | (?:could|can|would|will) \s+ (?:you|i|we)          # "could you", "can i"
      | i \s+ (?:want|need|would \s+ like) \s+ to          # "i want to", "i would like to"
      | the | a | an | my | your | some | this | that      # articles
    )\b
""", re.VERBOSE)
```

This removes words that carry no meaning for the game, anywhere in the sentence. The `\b` word
boundaries on both sides matter: `the` is removed, but `there` and `theme` stay as they are, and
the `a` inside `bag` is never touched. After this step, `Please could you TAKE the charger??`
reads simply as `take charger`.

#### Meta commands

```python
RE_META = re.compile(r"""
    ^(?:
        (?P<hint>      (?:(?:give\s+me|i\s+need|need|get)\s+)? (?:hint|hints|clue|nudge) )
      | (?P<help>      help | commands | how\s+to\s+play ... )
      | (?P<inventory> inventory | inv | i | what\s+(?:do\s+)?i\s+have ... )
      | (?P<time>      time | what\s+time (?:\s+is\s+it)? ... )
      | (?P<score>     score | stats ... )
      | (?P<quit>      quit | q | bye | give\s+up )
      | (?P<credits>   credits | about )
    )$
""", re.VERBOSE)
```

There is one **named group** per command, and the parser asks "which group matched?" to learn
the command's name. The `^...$` anchors force the *whole* input to match, so `hinted at` or
`timeline` are not mistaken for `hint` or `time`.

#### Entering a code

```python
_DIGIT = r"(?:\d|zero|oh|one|two|three|four|five|six|seven|eight|nine)"

RE_ENTER_CODE = re.compile(rf"""
    ^(?: enter | type | input | punch (?:\s+in)? | dial | key \s+ in | press | try | use )
     \s+
     (?: (?:code|pin|combination|number|digits) \s+ (?:is \s+)? )?   # optional "code"
     (?P<code> {_DIGIT} (?: [\s-]* {_DIGIT} )* )                       # 1234 / 1 2 3 4 / 1-2-3-4
     (?: \s+ (?:on|into|in|to|at|for|using) \s+ (?P<target> .+ ) )?    # "on door"
    $
""", re.VERBOSE)
```

The `code` group is "a digit, then any number of (optional spaces or hyphens + a digit)", so
`1234`, `1 2 3 4`, `1-2-3-4` and even `one two three four` all match. The pattern deliberately
does **not** check that there are exactly four digits. A 3-digit attempt is still recognised as
a code, so the game can reply "the keypad expects exactly 4 digits" instead of "I don't
understand". A second, smaller pattern (`RE_CODE_TOKEN`, `\d|\b(?:zero|one|...)\b`) then pulls
out the individual digits and turns words into numbers.

`RE_BARE_CODE` accepts a code typed on its own (`1 2 3 4`, `code 1234`), but only with real
numerals, so the word `one` on its own is not taken as a code.

#### Logging in

```python
RE_LOGIN = re.compile(r"""
    ^(?: log \s* in | sign \s* in | password | pass | pw | type | enter | input )
     (?: \s+ (?:with|using|as|is) )?                  # "log in with", "password is"
     (?: \s+ (?:password|pass|pw) (?:\s+is)? )?       # "enter password ..."
     (?: \s+ (?P<word> [a-z0-9]+ ) )?                 # the secret word (optional)
     (?: \s+ (?:on|into|in|to|at|for) \s+ (?P<target> .+ ) )?
    $
""", re.VERBOSE)
```

Almost everything is optional, which is why `password hunter2`, `log in with hunter2`,
`the password is Hunter2` and `type hunter2 on the laptop` all give the same result. The input
is lowercased first, so the password is case-insensitive. The target is captured generically,
so the game can notice when you try to type a password into the *wrong* thing.

#### Submitting

```python
RE_SUBMIT = re.compile(r"""
    ^(?:
        (?: submit | upload | send | hand \s+ in | turn \s+ in | deliver )
        (?: \s+ (?: project | work | homework | assignment | it | ... ) )?
      | (?: run | click | double \s+ click | open | launch ) \s+ submit \s+ project
    )
    (?: \s+ (?:to|on|via|using|from) \s+ (?P<target> .+ ) )?
    $
""", re.VERBOSE)
```

The pattern has two branches: "verb + optional thing" (`upload my homework to the portal`) and
"open the file" (`double-click submit_project`). The underscore was already turned into a space
by `RE_PUNCT`, so `submit_project` and `submit project` look the same here.

#### Using one thing on another

```python
RE_USE_ON = re.compile(r"""
    ^(?: use | apply | plug (?:\s+in)? | connect | attach | insert | put | stick )
     \s+ (?P<obj> .+? )                               # lazy!
     \s+ (?:on|onto|with|in|into|inside|to|up\s+to)
     \s+ (?P<target> .+ )
    $
""", re.VERBOSE)
```

Both objects are captured. The key detail is the **lazy** quantifier `.+?` in `obj`. It grabs as
little as possible and stops at the *first* linking word, so multi-word objects split correctly:
`plug the laptop charger into my dead laptop` → obj `laptop charger`, target `dead laptop` (both later mapped to canonical nouns).

#### Taking, looking, examining, opening

```python
RE_TAKE = re.compile(r"""
    ^(?: take (?:\s+out)? | grab | pick \s+ up | pick | get (?:\s+out)? | collect | ... )
     \s+ (?P<obj> .+? )
     (?: \s+ (?:up|out) )?                                    # "pick charger up"
     (?: \s+ (?:from|out\s+of|off|in|inside|under) \s+ (?P<target> .+ ) )?
    $
""", re.VERBOSE)

RE_LOOK = re.compile(r"""
    ^(?: look | l | peek | glance | peer | stare )
     (?: \s+ (?P<prep> around | at | underneath | under | beneath | below
                    | inside | into | in | behind | on | through | out ) )?
     (?: \s+ (?P<obj> .+ ) )?
    $
""", re.VERBOSE)
```

These handle synonyms with alternation (`take|grab|pick up|get|...`). Because of the `^` anchor
and the required `\s+` after the verb, `getting charger` does **not** match `get`. In `RE_LOOK`,
the longer prepositions come before their prefixes (`underneath` before `under`, `inside` before
`in`), so the full word is captured. `RE_EXAMINE` (`examine|inspect|check|read|...`) and
`RE_OPEN` (`open|unlock|unzip` + optional `with <tool>`) follow the same shape.

#### Nouns, and the typo fallback

```python
("charger", re.compile(r"""
    ^(?: (?:laptop|power) \s+ )?
     (?: charger | charging \s+ cable | cable | cord | adapter | brick
       | power \s+ (?:cable|cord|adapter|supply|brick) )$
""", re.VERBOSE)),
```

Every object in the game has an alias pattern like this, so `power cable`, `laptop charger` and
`adapter` all mean the same thing. The table is ordered from most to least specific. Only when
no alias regex matches does the parser try `difflib.get_close_matches` on each word (4+ letters)
and then run the regexes again, so `chrager` still becomes `charger`. This is a fallback, not a
replacement: the regexes always get the first try.

#### Hidden surprises

`game/easter_eggs.py` holds a separate table of `(regex, response)` pairs, all anchored with
`^...$` so they never steal a real command. What they match is left for you to discover.

Other edge cases handled:

- **Empty input** does nothing: no output, no error, no hint spam.
- **Very long input** (over 500 characters) gets a polite refusal.
- **Typos** in object names are corrected by the `difflib` fallback; short words (< 4 letters)
  are never "corrected".
- **Commands out of order** always get a specific (and hopefully funny) answer, never a generic error.

Every pattern has its own test class in [`tests/test_parser.py`](tests/test_parser.py),
including the edge cases above.

---

## 6. Project structure

```
regex-escape/
├── README.md              # this file
├── CLAUDE.md              # design notes
├── main.py                # entry point (window, or terminal fallback)
├── game/
│   ├── parser.py          # all grammar regexes + parse(text) -> Command
│   ├── easter_eggs.py     # (regex, response) table
│   ├── engine.py          # Game: stages, inventory, journal, hints, win; headless CLI
│   └── content.py         # all story text and hints (easy to proofread)
├── ui/
│   └── app.py             # tkinter: output box + input box, idle-hint timer
└── tests/
    ├── test_parser.py     # one test class per regex, with edge cases
    ├── test_engine.py     # golden path, wrong-order paths, hints, clock
    └── test_easter_eggs.py
```

`game/` never imports tkinter. The window only calls `game.respond(text)` and `game.hint()`,
so all game logic is tested without a display.
