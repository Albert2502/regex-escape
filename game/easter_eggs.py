"""Easter eggs: a table of ``(compiled_regex, response)`` pairs.

Kept apart from ``parser.py`` so the core grammar stays clean. To add an egg,
append a row to ``EASTER_EGGS``. Every pattern is ``^...$`` anchored, so eggs
only fire on the exact phrase and never steal a real game command
(``punch door`` is an egg, ``punch in 7316 on door`` is not).

Each input is tested twice: once fully normalized (punctuation and filler
words removed, see :func:`game.parser.normalize`) and once only "softly"
normalized (lowercase, whitespace collapsed) for eggs whose punctuation is
the joke, such as ``rm -rf /`` or ``:q``.

Stage-dependent jokes (the ``flex`` password, the mug note, ``remember``) live
in the engine, because they need game state.
"""

from __future__ import annotations

import re

from .parser import normalize, soft_normalize

_C = re.compile

EASTER_EGGS: list[tuple[re.Pattern, str]] = [
    # Order matters only where patterns overlap: 'sudo rm -rf' must hit rm before sudo.
    (_C(r"^(?:sudo\s+)?rm\s+-?rf\b.*$"),
     "The lab sysadmin materializes behind you. 'No.'"),
    (_C(r"^sudo\b.*$"),
     "You are not in the sudoers file. This incident will be reported."),
    (_C(r"^(?:xyzzy|plugh)$"),
     "Nothing happens. (Wrong game, but nice try.)"),
    (_C(r"^(?:flex|i\s+(?:love|hate)\s+flex|flex\s+(?:is\s+)?(?:great|bad|awful))$"),
     "You hear a faint, traumatic echo of lab 3. Please don't say that word."),
    (_C(r"^(?:lex|yacc|bison|antlr)$"),
     "Wrong course. Wrong decade."),
    (_C(r"^(?:regex|regexp|regexes|regular\s+expressions?)$"),
     "Now you have two problems."),
    (_C(r"^42$"),
     "The answer to life, the universe and everything. Not to the door, sadly."),
    (_C(r"^(?:print\s+)?hello\s+world$"),
     "Hello, world. The world does not answer. It's 3 AM."),
    (_C(r"^(?:sleep|nap|take\s+nap|go\s+(?:back\s+)?to\s+sleep|rest|close\s+eyes)$"),
     "You've done enough of that. That's literally how you got here."),
    (_C(r"^dance$"),
     "You dance. A lone security camera watches. It does not judge. (It does.)"),
    (_C(r"^(?:ls|ll|dir|pwd|cd)(?:\s+.*)?$"),
     "This is a text adventure, not a shell. (Though the lab does have one.)"),
    (_C(r"^(?:kick|break|smash|punch|hit|bash|force|ram)\s+(?:down\s+)?(?:door|keypad|lock)(?:\s+down|\s+open)?$"),
     "The door has seen worse. Your toe has not."),
    (_C(r"^remember\s+me$"),
     "You are a student. You are tired. You have a deadline. That's all the memory you need."),
    (_C(r"^remember\s+(?:the\s+)?alamo$"),
     "Wrong game."),
    (_C(r"^(?:wake\s+up|get\s+up|stand\s+up)$"),
     "You're up. Physically. Mentally, it's still 3 AM."),
    (_C(r"^(?:cry|scream|panic|yell|shout)$"),
     "You let out a small, dignified scream. The echo makes it significantly less dignified."),
    (_C(r"^git\s+\w+.*$"),
     "fatal: not a git repository (or any of the parent directories): .lab"),
    (_C(r"^(?::q!?|:wq!?|exit\s+vim|vim?|emacs|nano)$"),
     "You are now trapped in vim. Just kidding. You're trapped in a lab, which is similar."),
    (_C(r"^make(?:\s+\w+)?$"),
     "make: *** No rule to make target 'escape'.  Stop."),
    (_C(r"^(?:ask\s+)?(?:chat\s*gpt|ai|copilot|chatbot)(?:\s+.*)?$"),
     "You open a chatbot on your phone. It politely suggests reading the sticky note. Typical."),
    (_C(r"^(?:call|phone|text|email)\s+\w+.*$"),
     "Your phone is at 0%, in solidarity with your laptop."),
    (_C(r"^(?:eat|snack|eat\s+\w+)$"),
     "The only food here is a granola bar wrapper from last semester."),
    (_C(r"^pray(?:\s+.*)?$"),
     "You pray to the compiler gods. They reply with a warning: unused variable 'hope'."),
    (_C(r"^(?:wait|z|do\s+nothing)$"),
     "Time passes. The deadline doesn't."),
    (_C(r"^hack(?:\s+\w+)?$"),
     "You type furiously with two hands on one keyboard, Hollywood-style. Nothing happens."),
    (_C(r"^(?:cheat|cheats|iddqd|idkfa|up\s+up\s+down\s+down.*)$"),
     "Cheats disabled. This is a university; we have plagiarism software."),
    (_C(r"^jump$"),
     "You jump. The ceiling remains out of reach. So does sleep."),
    (_C(r"^open\s+sesame$"),
     "The door considers it. The door declines."),
    (_C(r"^(?:hi|hello|hey|yo)$"),
     "Hi. The security camera blinks once, which you choose to interpret as 'hi'."),
    (_C(r"^(?:thanks|thank\s+you|thx|ty)$"),
     "You're welcome. Now go submit that project."),
    (_C(r"^ping(?:\s+\w+)?$"),
     "PING door: Request timed out. The door is ignoring you."),
    (_C(r"^(?:where|who)\s+am\s+i$"),
     "A tired student, in a locked computer lab, at an hour that shouldn't exist."),
    (_C(r"^/?(?:summon\s+)?herobrine$"),
     "Herobrine joined the game."),
    (_C(r"^boto[sșş]ani$"),
     "A tiny squeak comes from behind you. You turn around: a little mouse is "
     "calmly munching on a piece of metal."),
]


def match_easter_egg(text: str) -> str | None:
    """Return the response of the first egg matching ``text``, or ``None``."""
    candidates = [normalize(text), soft_normalize(text)]
    for pattern, response in EASTER_EGGS:
        for candidate in candidates:
            if candidate and pattern.match(candidate):
                return response
    return None
