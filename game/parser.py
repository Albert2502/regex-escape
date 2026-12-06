"""Regular-expression command parser for "3 AM in the Lab".

This module is the graded part of the project. It turns free-form player
input such as ``"Please could you TAKE the charger??"`` into a structured
:class:`Command` (``verb``, ``obj``, ``target``, ``code``, ...).

Pipeline
--------
1. **Normalization** (``RE_APOSTROPHE``, ``RE_PUNCT``, ``RE_FILLER``,
   ``RE_WHITESPACE``): lowercase, drop punctuation, drop politeness words and
   articles, collapse whitespace.
2. **Grammar**: the normalized text is matched against an ordered list of
   anchored patterns (``GRAMMAR``). The first pattern that matches wins.
   Order matters: specific patterns (enter a code, submit) come before
   generic ones (use, take, look).
3. **Noun canonicalization** (``NOUN_PATTERNS``): captured objects such as
   ``"coffee mug"`` or ``"power cable"`` are mapped to canonical names
   (``"mug"``, ``"charger"``). Only if no noun regex matches do we fall back
   to ``difflib`` typo correction (``"chrager"`` -> ``"charger"``). The fuzzy
   step is a *fallback*, not a replacement for the regexes.

Every pattern is compiled once at import time and is ``^...$`` anchored, so a
word can never match inside a longer word (``getting`` is not ``get``,
``hinted`` is not ``hint``).
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import Callable

MAX_INPUT_LENGTH = 500


@dataclass(frozen=True)
class Command:
    """A parsed player command.

    Attributes:
        verb: action name, e.g. ``"take"``, ``"use"``, ``"enter_code"``,
            ``"hint"``; ``"unknown"`` if nothing matched, ``"empty"`` for
            blank input, ``"too_long"`` for input over 500 characters and
            ``"bad_code"`` for a keypad code that is not exactly 4 digits.
        obj: the (canonicalized) direct object, e.g. ``"charger"``.
        target: the (canonicalized) second object, e.g. ``"laptop"`` in
            ``use charger on laptop``.
        code: digits typed for the keypad / the password word for ``login``.
        raw: the original, untouched input.
        prep: preposition for look/examine (``"under"``, ``"in"``, ...).
        pattern: name of the regex that matched (handy for debugging/tests).
    """

    verb: str
    obj: str | None = None
    target: str | None = None
    code: str | None = None
    raw: str = ""
    prep: str | None = None
    pattern: str | None = None


# ==========================================================================
# 1. Normalization
# ==========================================================================

RE_APOSTROPHE = re.compile(r"[’'`]")
"""Apostrophes are deleted, not replaced by a space, so ``I'd`` -> ``id``,
``let's`` -> ``lets`` and the filler pattern can recognise them as one word."""

RE_PUNCT = re.compile(
    r"""
      _                         # underscores: 'submit_project' -> 'submit project'
    | (?! (?<=\d) - (?=\d) )    # keep a hyphen ONLY when it sits between two digits,
      [^\w\s]                   # so '1-2-3-4' survives but 'post-it' -> 'post it';
                                # every other symbol (?!.,:;"()[] ...) becomes a space
    """,
    re.VERBOSE,
)
"""Any punctuation or symbol, except a hyphen between two digits.

The negative lookahead wraps a lookbehind + lookahead pair: it rejects the
match exactly when the current character is ``-`` with a digit on both sides.
This keeps hyphenated keypad codes intact for ``RE_ENTER_CODE``."""

RE_FILLER = re.compile(
    r"""
    \b(?:
        please | pls | plz | kindly | just | quickly | carefully | now | then
      | (?:could|can|would|will) \s+ (?:you|i|we) (?:\s+please)?    # could you / can i
      | i \s+ (?:want|need|would \s+ like|wanna|am \s+ going|will) \s+ to
      | id \s+ like \s+ to | lets | let \s+ me | try \s+ to | go \s+ ahead \s+ and
      | the | a | an | my | your | some | this | that                # articles/determiners
    )\b
    """,
    re.VERBOSE,
)
"""Politeness words, articles and "I want to"-style preambles, anywhere in the
sentence. ``\\b`` on both sides means ``the`` is removed but ``there`` and
``theme`` are not; ``a`` is removed but ``bag`` keeps its ``a``."""

RE_WHITESPACE = re.compile(r"\s+")
"""Runs of spaces, tabs and newlines; collapsed to a single space."""


def normalize(text: str) -> str:
    """Return the canonical form of ``text`` that the grammar patterns expect.

    >>> normalize("  Please could you TAKE the charger??  ")
    'take charger'
    """
    text = text.lower()
    text = RE_APOSTROPHE.sub("", text)
    text = RE_PUNCT.sub(" ", text)
    text = RE_FILLER.sub(" ", text)
    return RE_WHITESPACE.sub(" ", text).strip()


def soft_normalize(text: str) -> str:
    """Lowercase and collapse whitespace only, keeping punctuation.

    Used by the easter-egg table for inputs where the symbols ARE the joke
    (``rm -rf /``, ``cd ..``, ``:q``)."""
    return RE_WHITESPACE.sub(" ", text.lower()).strip()


# ==========================================================================
# 2. Grammar patterns
# ==========================================================================

# Prepositions that link an object to a target: "use X on Y", "plug X into Y".
_LINK = r"(?:on|onto|with|in|into|inside|to|up\s+to)"

# A single keypad digit: a numeral or a spelled-out number ("one two three four").
_DIGIT = r"(?:\d|zero|oh|one|two|three|four|five|six|seven|eight|nine)"

RE_META = re.compile(
    r"""
    ^(?:
        (?P<hint>      (?:(?:give\s+me|i\s+need|need|get|want|show|request)\s+)?
                       (?:hint|hints|clue|clues|nudge) )
      | (?P<help>      help (?:\s+me)? | commands | how\s+to\s+play | instructions
                     | what\s+do (?:\s+i\s+do)? )       # 'what can I do' -> filler -> 'what do'
      | (?P<inventory> inventory | inv | i | items | pockets
                     | (?:check|show|open|view|look\s+at)\s+(?:inventory|items|pockets)
                     | what\s+(?:do\s+)?i\s+(?:have|carry) )
      | (?P<time>      time | (?:check|show|what)\s+time (?:\s+is\s+it)? )
      | (?P<score>     score | stats | (?:check|show)\s+(?:score|stats) )
      | (?P<quit>      quit | q | bye | give\s+up )
      | (?P<credits>   credits | about | authors? )
    )$
    """,
    re.VERBOSE,
)
"""Meta commands (no game object involved): hint, help, inventory, time,
score, quit, credits. Each alternative is a named group, and the whole thing
is ``^...$`` anchored, so ``hinted at`` or ``timeline`` do NOT match."""

RE_REMEMBER = re.compile(
    r"""
    ^(?: remember | recall | remind \s+ me (?:\s+of)? | memory | memories | journal )
     (?: \s+ (?P<what> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""The ``remember`` journal. The optional ``what`` group lets the engine react
to ``remember to submit`` (a gentle hint) and other variants."""

RE_ENTER_CODE = re.compile(
    rf"""
    ^(?: enter | type | input | punch (?:\s+in)? | dial | key \s+ in | press | try | use )
     \s+
     (?: (?:code|pin|combination|number|digits) \s+ (?:is \s+)? )?   # 'enter code 1234'
     (?P<code> {_DIGIT} (?: [\s-]* {_DIGIT} )* )                       # 1234 / 1 2 3 4 / 1-2-3-4
     (?: \s+ (?:on|into|in|to|at|for|using) \s+ (?P<target> .+ ) )?    # 'on door', 'into keypad'
    $
    """,
    re.VERBOSE,
)
"""Typing a keypad code: ``enter 1234 on door``, ``type 1-2-3-4 into keypad``,
``punch in code 1 2 3 4``, even ``dial one two three four``.

Digits may be separated by spaces or hyphens (``[\\s-]*`` between digits).
The digit count is NOT restricted here on purpose: we want to recognise
``enter 123 on door`` as a code attempt so the engine can answer
"exactly 4 digits, please" instead of "unknown command"."""

RE_BARE_CODE = re.compile(
    r"""
    ^(?: (?:code|pin) \s+ (?:is \s+)? )?
     (?P<code> \d (?: [\s-]* \d )* )
    $
    """,
    re.VERBOSE,
)
"""A code typed on its own, with no verb: ``1234``, ``1 2 3 4``, ``code 1234``.
Only numerals are allowed here (``one`` alone should not be a code)."""

RE_SUBMIT = re.compile(
    r"""
    ^(?:
        (?: submit | upload | send | hand \s+ in | turn \s+ in | deliver )
        (?: \s+ (?P<obj> project | work | homework | assignment | it | code | files?
                       | prt \s+ project | submit \s+ project ) )?
      | (?: run | click | double \s+ click | open | launch | execute | start )
        \s+ (?: on \s+ )? submit \s+ project              # 'run submit_project'
    )
    (?: \s+ (?:to|on|via|using|from) \s+ (?P<target> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""Submitting the project: ``submit project``, ``upload my homework to the
portal``, ``hand in the work``, ``run submit_project`` (the underscore was
turned into a space by ``RE_PUNCT``)."""

RE_LOGIN = re.compile(
    r"""
    ^(?: log \s* in | sign \s* in | password | passwd | pass | pw | type | enter | input )
     (?: \s+ (?:with|using|as|is) )?
     (?: \s+ (?:password|pass|pw) (?:\s+is)? )?      # 'enter password hunter2'
     (?: \s+ (?P<word> [a-z0-9]+ ) )?                # the secret word (optional)
     (?: \s+ (?:on|into|in|to|at|for) \s+ (?P<target> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""Logging in: ``password hunter2``, ``login hunter2``, ``type hunter2 on laptop``,
``the password is HUNTER2`` (case-insensitive because input is lowercased).

The word is optional so that a bare ``login`` gets a helpful prompt. The
target is captured generically so ``enter hunter2 on door`` can get a specific
"the door wants a code, not a password" reply."""

RE_USE_ON = re.compile(
    rf"""
    ^(?: use | apply | plug (?:\s+in)? | connect | attach | insert | put | stick
       | hook (?:\s+up)? )
     \s+ (?P<obj> .+? )             # lazy: stop at the FIRST linking preposition
     \s+ {_LINK}
     \s+ (?P<target> .+ )
    $
    """,
    re.VERBOSE,
)
"""Two-object actions: ``use X on Y``, ``plug X into Y``, ``connect X to Y``,
``put X in Y``. The object group is lazy (``.+?``) so multi-word objects work:
``plug laptop charger into dead laptop`` -> obj ``laptop charger``."""

RE_CHARGE = re.compile(
    r"""
    ^(?: recharge | charge | power \s+ (?:up|on) | turn \s+ on | switch \s+ on
       | boot (?:\s+up)? | start (?:\s+up)? | plug \s+ in | plug )
     \s+ (?P<obj> .+? )
     (?: \s+ (?:with|using|via) \s+ (?P<target> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""Powering things on: ``charge laptop``, ``turn on the computer``,
``plug in charger``, ``charge laptop with charger``."""

RE_USE = re.compile(r"^(?:use|activate|operate|interact\s+with)\s+(?P<obj>.+)$")
"""Single-object ``use X`` (tried after ``RE_USE_ON``)."""

RE_TAKE = re.compile(
    r"""
    ^(?: take (?:\s+out)? | grab | pick \s+ up | pick | get (?:\s+out)? | collect
       | fetch | snatch | steal | pocket )
     \s+ (?P<obj> .+? )
     (?: \s+ (?:up|out) )?                                          # 'pick charger up'
     (?: \s+ (?:from|out\s+of|off|in|inside|under) \s+ (?P<target> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""Taking things, with synonyms: take, grab, pick up, get, collect...
``getting charger`` does NOT match because ``get`` must be followed by
whitespace. ``take charger from backpack`` captures the source as target."""

RE_LOOK = re.compile(
    r"""
    ^(?: look | l | peek | glance | peer | stare )
     (?: \s+ (?P<prep> around | at | underneath | under | beneath | below
                    | inside | into | in | behind | on | through | out ) )?
     (?: \s+ (?P<obj> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""Looking: ``look``, ``look around``, ``look at laptop``, ``look under desk``.
Longer prepositions are listed before their prefixes (``underneath`` before
``under``, ``inside`` before ``in``) so the alternation picks the full word."""

RE_EXAMINE = re.compile(
    r"""
    ^(?: examine | inspect | check (?:\s+out)? | read | search | study | x | view
       | observe | investigate | describe )
     (?: \s+ (?P<prep> underneath | under | beneath | below | inside | in | behind | on ) )?
     \s+ (?P<obj> .+ )
    $
    """,
    re.VERBOSE,
)
"""Examining: ``examine laptop``, ``read sticky note``, ``check under desk``.
Unlike ``look``, an object is required (``read`` alone means nothing)."""

RE_OPEN = re.compile(
    r"""
    ^(?: open | unlock | unzip | unseal )
     \s+ (?P<obj> .+? )
     (?: \s+ (?:with|using) \s+ (?P<target> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""Opening/unlocking: ``open backpack``, ``unzip bag``, ``unlock door with code 1234``."""

RE_DRINK = re.compile(r"^(?:drink|sip|chug|taste|slurp)\s+(?P<obj>.+)$")
"""Drinking (mostly the cold coffee)."""

RE_GO = re.compile(
    r"""
    ^(?: go | walk | run | leave | escape | exit | head | move \s+ to )
     (?: \s+ (?:to|through|out(?:\s+of)?|outside|towards?|into) )?
     (?: \s+ (?P<obj> .+ ) )?
    $
    """,
    re.VERBOSE,
)
"""Movement attempts: ``leave``, ``go to door``, ``walk out of the lab``."""

RE_MOVE = re.compile(
    r"""
    ^(?: lift | move | shift | raise | push | pull | slide | flip | tilt | nudge
       | turn \s+ over | spin )
     \s+ (?P<obj> .+? )
     (?: \s+ (?:aside|away|over|up|around) )?
    $
    """,
    re.VERBOSE,
)
"""Moving objects: ``lift the mug``, ``move mug aside``, ``push door``."""


def _code_cmd(m: re.Match, raw: str, name: str) -> Command:
    """Build an ``enter_code`` (or ``bad_code``) command from a code match."""
    digits = extract_code(m.group("code"))
    target = canonical_noun(m.groupdict().get("target"))
    verb = "enter_code" if len(digits) == 4 else "bad_code"
    return Command(verb, target=target, code=digits, raw=raw, pattern=name)


def _meta_cmd(m: re.Match, raw: str, name: str) -> Command:
    verb = next(k for k, v in m.groupdict().items() if v is not None)
    return Command(verb, raw=raw, pattern=name)


def _simple(verb: str) -> Callable[[re.Match, str, str], Command]:
    """Builder for patterns with optional ``obj``/``target``/``prep`` groups."""

    def build(m: re.Match, raw: str, name: str) -> Command:
        g = m.groupdict()
        return Command(
            verb,
            obj=canonical_noun(g.get("obj")),
            target=canonical_noun(g.get("target")),
            prep=g.get("prep"),
            raw=raw,
            pattern=name,
        )

    return build


def _remember_cmd(m: re.Match, raw: str, name: str) -> Command:
    return Command("remember", obj=m.group("what"), raw=raw, pattern=name)


def _login_cmd(m: re.Match, raw: str, name: str) -> Command:
    return Command("login", code=m.group("word"), target=canonical_noun(m.group("target")),
                   raw=raw, pattern=name)


def _submit_cmd(m: re.Match, raw: str, name: str) -> Command:
    return Command("submit", obj="project", target=canonical_noun(m.group("target")),
                   raw=raw, pattern=name)


# Ordered grammar: (name, pattern, builder). First match wins.
GRAMMAR: list[tuple[str, re.Pattern, Callable[[re.Match, str, str], Command]]] = [
    ("RE_META", RE_META, _meta_cmd),
    ("RE_REMEMBER", RE_REMEMBER, _remember_cmd),
    ("RE_ENTER_CODE", RE_ENTER_CODE, _code_cmd),
    ("RE_BARE_CODE", RE_BARE_CODE, _code_cmd),
    ("RE_SUBMIT", RE_SUBMIT, _submit_cmd),
    ("RE_LOGIN", RE_LOGIN, _login_cmd),
    ("RE_USE_ON", RE_USE_ON, _simple("use")),
    ("RE_CHARGE", RE_CHARGE, _simple("charge")),
    ("RE_USE", RE_USE, _simple("use")),
    ("RE_TAKE", RE_TAKE, _simple("take")),
    ("RE_LOOK", RE_LOOK, _simple("look")),
    ("RE_EXAMINE", RE_EXAMINE, _simple("examine")),
    ("RE_OPEN", RE_OPEN, _simple("open")),
    ("RE_DRINK", RE_DRINK, _simple("drink")),
    ("RE_GO", RE_GO, _simple("go")),
    ("RE_MOVE", RE_MOVE, _simple("move")),
]


# ==========================================================================
# 3. Codes and nouns
# ==========================================================================

RE_CODE_TOKEN = re.compile(r"\d|\b(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)\b")
"""One digit inside a captured code: a numeral or a spelled-out number."""

_WORD_DIGITS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
                "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9"}


RE_MEMORY_TOPIC = re.compile(
    r"""
      (?P<code>     \b (?: code | pin | combination | digits ) \b )     # 'remember the exit code'
    | (?P<password> \b (?: password | passwd | pw | login | log \s+ in ) \b )
    """,
    re.VERBOSE,
)
"""Topic of a ``remember <topic>`` question. Uses ``search`` (not ``match``), so the
keyword may appear anywhere: ``remember what the code was``, ``remember door code``,
``remember laptop password``. ``\\b`` keeps ``encode`` or ``passwords`` out."""


def memory_topic(what: str | None) -> str | None:
    """Return the topic of ``remember <what>``: ``"code"``, ``"password"``, a
    canonical noun (``"charger"``, ``"note"``, ...) or ``None`` if unrecognised."""
    if not what:
        return None
    m = RE_MEMORY_TOPIC.search(what)
    if m:
        return m.lastgroup
    noun = canonical_noun(what)
    if noun in KNOWN_NOUNS:
        return noun
    for word in what.split():  # 'remember where charger was' -> 'charger'
        noun = canonical_noun(word)
        if noun in KNOWN_NOUNS:
            return noun
    return None


def extract_code(text: str | None) -> str:
    """Return just the digits of a code: ``"1 - 2 three four"`` -> ``"1234"``."""
    if not text:
        return ""
    return "".join(_WORD_DIGITS.get(t, t) for t in RE_CODE_TOKEN.findall(text.lower()))


# Canonical noun -> alias pattern. ORDER MATTERS: more specific nouns first
# ("mug note" before "note"/"mug", "laptop charger" before "laptop").
NOUN_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("mug_note", re.compile(r"""
        ^(?: (?:second|other|another|2nd|old|coffee|mug|hidden) \s+ (?:sticky \s+)? note
           | (?:sticky \s+)? note \s+ (?:under|beneath|from|on) \s+ (?:coffee \s+)? (?:mug|cup) )$
        """, re.VERBOSE)),
    ("charger", re.compile(r"""
        ^(?: (?:laptop|power) \s+ )?
         (?: charger | charging \s+ cable | cable | cord | adapter | brick
           | power \s+ (?:cable|cord|adapter|supply|brick) )$
        """, re.VERBOSE)),
    ("laptop", re.compile(r"""
        ^(?: (?:dead|my|your) \s+ )?
         (?: laptop | computer | pc | notebook | macbook | thinkpad | keyboard
           | login (?:\s+(?:screen|prompt|box))? | desktop )$
        """, re.VERBOSE)),
    ("monitor", re.compile(r"^(?:monitor|screen|display|external\s+monitor)$")),
    ("note", re.compile(r"""
        ^(?: (?:sticky|yellow|first|password) \s+ )?
         (?: note | post \s* it | sticky | paper | sticky \s+ note )
         (?: \s+ on \s+ (?:monitor|screen) )?$
        """, re.VERBOSE)),
    ("mug", re.compile(r"^(?:cold\s+)?(?:(?:coffee\s+)?(?:mug|cup)|coffee)$")),
    ("backpack", re.compile(r"^(?:backpack|back\s+pack|bag|rucksack|knapsack|schoolbag)$")),
    ("desk", re.compile(r"^(?:desk|table|workstation|work\s+desk)$")),
    ("keypad", re.compile(r"^(?:keypad|key\s+pad|pad|panel|lock|numpad|door\s+keypad|keypad\s+on\s+door)$")),
    ("door", re.compile(r"^(?:door|lab\s+door|exit|exit\s+door|locked\s+door|hallway|out)$")),
    ("window", re.compile(r"^windows?$")),
    ("whiteboard", re.compile(r"^(?:white\s*board|board|automaton|drawing)$")),
    ("clock", re.compile(r"^(?:wall\s+)?clock$")),
    ("chair", re.compile(r"^(?:office\s+)?chair$")),
    ("camera", re.compile(r"^(?:(?:security\s+)?camera|cctv)$")),
    ("project", re.compile(r"^(?:prt\s+)?(?:project|homework|assignment|submit\s+project|file)$")),
    ("room", re.compile(r"^(?:room|lab|around|here|surroundings|everything)$")),
    ("me", re.compile(r"^(?:me|myself|self|yourself)$")),
    ("floor", re.compile(r"^(?:floor|ground)$")),
    ("ceiling", re.compile(r"^ceiling$")),
]
KNOWN_NOUNS = frozenset(name for name, _ in NOUN_PATTERNS)

# Vocabulary for the difflib fallback (single words that appear in NOUN_PATTERNS).
_FUZZY_VOCAB = sorted({
    "charger", "cable", "adapter", "laptop", "computer", "notebook", "keyboard", "monitor",
    "screen", "display", "sticky", "note", "coffee", "backpack", "rucksack", "desk", "table",
    "keypad", "door", "window", "whiteboard", "clock", "chair", "camera", "project",
    "homework", "assignment", "ceiling", "floor", "second", "other",
})
FUZZY_CUTOFF = 0.8


def _match_noun(phrase: str) -> str | None:
    for name, pattern in NOUN_PATTERNS:
        if pattern.match(phrase):
            return name
    return None


def canonical_noun(phrase: str | None) -> str | None:
    """Map a captured object phrase to a canonical noun.

    1. Try every regex in ``NOUN_PATTERNS`` (the real work).
    2. Fallback: correct each word of 4+ letters with ``difflib`` against a
       small vocabulary (``chrager`` -> ``charger``, ``stikcy`` -> ``sticky``)
       and try the regexes again.
    3. Otherwise return the phrase unchanged, so the engine can say
       "you don't see any 'banana' here".
    """
    if phrase is None:
        return None
    phrase = phrase.strip()
    if not phrase:
        return None
    found = _match_noun(phrase)
    if found:
        return found
    corrected = []
    for word in phrase.split():
        if len(word) >= 4 and word not in _FUZZY_VOCAB:
            close = difflib.get_close_matches(word, _FUZZY_VOCAB, n=1, cutoff=FUZZY_CUTOFF)
            word = close[0] if close else word
        corrected.append(word)
    return _match_noun(" ".join(corrected)) or phrase


# ==========================================================================
# Entry point
# ==========================================================================

def parse(text: str) -> Command:
    """Parse raw player input into a :class:`Command`.

    Never raises: blank input gives ``verb="empty"``, input over
    ``MAX_INPUT_LENGTH`` characters gives ``verb="too_long"`` and anything the
    grammar does not cover gives ``verb="unknown"``.
    """
    raw = text
    if not text or not text.strip():
        return Command("empty", raw=raw)
    if len(text) > MAX_INPUT_LENGTH:
        return Command("too_long", raw=raw)
    norm = normalize(text)
    for name, pattern, build in GRAMMAR:
        m = pattern.match(norm)
        if m:
            return build(m, raw, name)
    return Command("unknown", raw=raw)
