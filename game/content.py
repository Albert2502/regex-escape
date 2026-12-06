"""All story text for "3 AM in the Lab".

Everything the player can read lives here, so the wording can be proofread
and changed without touching any game logic. The engine only picks which
string to show; it never builds story text itself (apart from filling in
a few ``{placeholders}``).
"""

from __future__ import annotations

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

TITLE = "3 AM in the Lab"

EXIT_CODE = "7316"
PASSWORD = "flex"

START_HOUR = 3       # the game starts at 3:00 AM
DEADLINE_HOUR = 8    # the project is due at 8:00 AM
# One real second = 30 in-game seconds, so the 5-hour night lasts 10 real minutes.
GAME_SECONDS_PER_REAL_SECOND = 30

# --------------------------------------------------------------------------
# Intro / help / misc
# --------------------------------------------------------------------------

INTRO = """\
=============== 3 AM IN THE LAB ===============

You wake up with your face on a keyboard. The letters Q, W, E, R, T
and Y are slowly fading from your cheek.

The clock on the wall says 3:00 AM. The lab is dark. Everyone is gone.
Your PrT project is due at 8:00 AM.

GOAL: submit the project and get out.
"""

INTRO_REMINDER = "Type 'look' to look around, 'help' for commands, 'hint' if you get stuck."

HELP = """\
Things you can try (plain English works, e.g. "please pick up the mug"):
  look / look around          look at <thing> / look under <thing>
  examine, read <thing>       take, grab, pick up <thing>
  open <thing>                use <thing> on <other thing>
  password <word>             submit project
  enter <code> on door        go / leave
  inventory (i)               remember   (what you have found so far)
  time                        score
  hint                        help
  quit"""

UNKNOWN = [
    "Your sleep-deprived brain can't parse that.",
    "That's not a command. That's a cry for help. (Try 'help'.)",
    "Syntax error near '{word}'. Your inner compiler refuses.",
    "You think about it really hard. Nothing happens.",
    "No production in your grammar matches that.",
]

TOO_LONG = ("Whoa. That's longer than your project's README. "
            "Try something under 500 characters.")

UNKNOWN_OBJECT = "You don't see any '{obj}' here. It's 3 AM; you might be hallucinating."
WHAT_OBJECT = "{verb} what?"

ALREADY_WON = "You're already out. Go home. Sleep in an actual bed."

QUIT = ("There is no quitting. The deadline is at 8:00 AM.\n"
        "(Fine. Closing the lab simulation. Your project remains unsubmitted.)")

CREDITS = """\
3 AM in the Lab: a regex-powered text adventure
Course:    Programarea translatoarelor (PrT)
Powered by re.compile. No Flex was harmed (it harmed us)."""

# --------------------------------------------------------------------------
# Room description (pieces chosen by game state)
# --------------------------------------------------------------------------

ROOM = """\
You are in the computer lab, lit only by the green EXIT sign above the door.
On your desk: {laptop}, a monitor with a yellow sticky note
on it, and a mug of cold coffee.
{backpack}
The door is shut. A small keypad next to it glows {keypad}.
On the whiteboard, someone drew a finite automaton and labelled it 'pain'."""

ROOM_LAPTOP = {
    "dead": "your laptop (dead, black screen)",
    "login": "your laptop (awake, demanding a password)",
    "desktop": "your laptop (logged in, a file called submit_project on the desktop)",
    "submitted": "your laptop (proudly showing 'Submission received')",
}

ROOM_BACKPACK = {
    "missing": "Your backpack isn't on the desk where you left it. Weird.",
    "found": "Your backpack is slumped under the desk, zipped shut.",
    "open": "Your backpack lies open under the desk. Your charger is peeking out.",
    "empty": "Your backpack lies open under the desk, now charger-free.",
}

ROOM_KEYPAD = {"locked": "red", "known": "red, waiting for the code you now know"}

# --------------------------------------------------------------------------
# Object descriptions
# --------------------------------------------------------------------------

DESCRIBE = {
    "desk": "Your desk. Laptop, monitor, cold coffee. There's a dark shape underneath it.",
    "desk_after": "Your desk. Laptop, monitor, cold coffee. Home sweet home.",
    "laptop_dead": "Your laptop. Black screen, no lights. Dead as a disco. "
                   "It ran out of battery while you slept on it.",
    "laptop_login": "The laptop shows a login prompt: 'Password: _'. "
                    "The sticky note on the monitor seems relevant.",
    "laptop_desktop": "You're logged in. On the desktop sits one file: submit_project.",
    "laptop_submitted": "The portal says 'Submission received'. Below it, in big digits: "
                        "door exit code " + EXIT_CODE + ".",
    "monitor": "An external monitor. A yellow sticky note is stuck to its frame.",
    "note": "The sticky note says, in your own handwriting:\n"
            "    'password: the tool you love to hate'",
    "mug": "A mug of coffee, brewed roughly 11 hours ago. A thin film has formed on top. "
           "The mug sits a little crooked, as if something is under it.",
    "mug_after": "A mug of coffee, brewed roughly 11 hours ago. You moved it already.",
    "mug_note": "The second sticky note, the one from under the mug, says:\n"
                "    'Finish the project in time. Time flies like an arrow; fruit flies\n"
                "     like a banana; your deadline flies like a Boeing at 8:00 AM.\n"
                "     -- Past You'",
    "backpack_missing": "Your backpack isn't on the desk. You definitely had it. "
                        "Where do things go when you kick them in your sleep?",
    "backpack_closed": "Your trusty backpack, zipped shut. It holds your entire life.",
    "backpack_open": "The backpack is open: a crumpled handout on finite automata, "
                     "three pens (two dead) and your laptop charger.",
    "backpack_empty": "The backpack is open: a crumpled handout on finite automata "
                      "and three pens (two dead). The charger is with you now.",
    "charger": "Your laptop charger. The single most important object in academia.",
    "charger_unknown": "What charger? You can't see one. Your laptop could really use one, though.",
    "door": "A heavy lab door, electronically locked for the night. "
            "A small keypad next to it wants a 4-digit code.",
    "keypad": "A 4-digit keypad. The red LED blinks patiently, like a cursor.",
    "window": "Through the window: the dark campus. A single light is on in the "
              "dean's office. Some mysteries are better left alone.",
    "whiteboard": "A finite automaton with states q0 to q4, labelled 'pain'. Under it "
                  "someone wrote (a|b)*abb and 'I'm not crying, you're crying'.",
    "clock": "The wall clock says {time}. Deadline: 8:00 AM.",
    "chair": "Your chair. It squeaks. It has a lot to say about your posture.",
    "camera": "A security camera blinks red in the corner. It has seen things.",
    "project": "Your PrT project: a text adventure with a regex parser. Very meta. "
               "It lives on your laptop.",
    "me": "You look like someone who fell asleep on a keyboard. Because you did.",
    "floor": "Linoleum, the color of despair. A pen cap and some dust bunnies.",
    "ceiling": "Ceiling tiles. You count them. There are 42. Of course there are.",
}

# --------------------------------------------------------------------------
# Puzzle chain messages
# --------------------------------------------------------------------------

LOOK_UNDER = {
    "desk": "You crouch and peek under the desk. There it is: your backpack, "
            "kicked under there by sleeping-you. It's zipped shut.",
    "desk_again": "Your backpack is still down there. Nothing else, except dust.",
    "laptop": "Crumbs. Ancient, fossilized crumbs.",
    "chair": "A piece of gum from a previous generation. You leave it alone.",
    "door": "A sliver of hallway light. Freedom is 2 cm away and 4 digits wide.",
    "keypad": "Wires. Very secure-looking wires. You decide not to touch them.",
    "monitor": "Cables. So many cables. None of them are your charger.",
    "default": "Nothing under there but disappointment.",
}

TAKE = {
    "backpack_missing": "Take what? Your backpack isn't on the desk where you left it.",
    "backpack": "You drag your backpack out from under the desk. It's zipped shut.",
    "backpack_held": "You already have your backpack.",
    "charger_in_closed_bag": "It's probably in your backpack. Which is still zipped.",
    "charger": "You take the charger. It feels like holding hope with a cable attached.",
    "charger_have": "You already have the charger. You're clutching it like a lifeline.",
    "laptop": "You hug your laptop. It's cold. Maybe it needs power more than affection.",
    "laptop_on": "It's plugged in and working. Don't you dare unplug it.",
    "note": "You peel the note off the monitor, read it, and stick it back. It says:\n"
            "    'password: the tool you love to hate'",
    "project": "It's a file. You can't take it with your hands. Maybe submit it?",
    "fixed": "The {obj} is not going anywhere. Neither are you, apparently.",
    "default": "You can't take that.",
}

OPEN = {
    "backpack_missing": "Open what? Your backpack isn't on the desk. Where did it go?",
    "backpack": "You unzip the backpack. Inside: a crumpled handout on finite automata, "
                "three pens (two dead) and... your laptop charger!",
    "backpack_open": "It's already open. The charger is right there.",
    "backpack_empty": "It's open. Just pens and a handout now.",
    "door": "Locked. The keypad next to it wants a 4-digit code.",
    "laptop_dead": "You open the lid. Black screen. It's dead, Jim.",
    "laptop_on": "The lid is already open and the screen is glowing at you.",
    "window": "Sealed shut. The university doesn't trust students near open windows during exams.",
    "mug": "It's a mug. It's already as open as mugs get.",
    "default": "You can't open that.",
}

POWER = {
    "no_charger": "You don't have a charger. The laptop stays dead. Maybe your backpack...?",
    "already": "It's already on. The charger LED glows smugly.",
    "ok": ("You plug the charger into the laptop. A tiny LED lights up. The fans spin.\n"
           "The laptop boots and shows a login prompt:  Password: _\n"
           "(Hm. There's a sticky note on the monitor.)"),
}

LOGIN = {
    "dead": "You type passionately on the keyboard of a dead laptop. Nothing happens.",
    "dead_flex": "You type 'flex' on a dead laptop. Even Flex can't raise the dead.",
    "already": "You're already logged in. Typing the password again just hurts.",
    "empty": "The prompt blinks: 'Password: _'. Type it like: password <word>",
    "ok": ("You type 'flex'. A shiver runs down your spine. ACCESS GRANTED.\n"
           "The desktop appears. One file sits there, glowing: submit_project"),
    "wrong": "INCORRECT PASSWORD. The login box shakes its head at you.",
    "wrong_no_note": "INCORRECT PASSWORD. (Did you write it down somewhere? Past-you loves sticky notes.)",
    "wrong_tool": "Close. Same trauma, wrong tool. INCORRECT PASSWORD.",
    "wrong_weak": "INCORRECT. Also, please never use that password anywhere, ever.",
    "wrong_target_door": "The door doesn't take passwords. It wants a 4-digit code.",
    "wrong_target": "You type into the {obj}. It is not that kind of device.",
}

WRONG_TOOL_PASSWORDS = {"lex", "yacc", "bison", "antlr", "regex", "awk", "sed"}
WEAK_PASSWORDS = {"password", "1234", "12345", "123456", "admin", "qwerty", "root", "letmein"}

SUBMIT = {
    "dead": "Submit it how? Your laptop is dead and telepathic upload isn't a thing yet.",
    "locked": "The laptop wants a password first. Bureaucracy, even at 3 AM.",
    "already": "Already submitted. Submitting twice won't double your grade.",
    "ok": ("You double-click submit_project.\n"
           "  Uploading... [#####-----] 50%\n"
           "  Uploading... [##########] 100%\n"
           "UNIVERSITY PORTAL: Submission received at {time}. Good luck!\n"
           "SECURITY NOTICE: Building is in night lockdown.\n"
           "                 Lab door exit code: " + EXIT_CODE + "\n"
           "(You make a mental note: " + EXIT_CODE + ".)"),
}

CODE = {
    "bad_length": "The keypad expects exactly 4 digits. You gave it {n}. It beeps, offended.",
    "unknown": "The keypad blinks red. You don't even know the code yet.",
    "lucky_guess": ("The keypad pauses... then blinks red. Even if that was a lucky guess, "
                    "the door doesn't open for people who haven't submitted. "
                    "(Seriously, how did you guess that?)"),
    "wrong": "BEEP. Red light. Wrong code. (Do you remember what the portal said?)",
    "wrong_target": "You can't enter a code into the {obj}.",
}

DRINK = {
    "first": ("Cold, bitter, 11 hours old. You feel... slightly worse and slightly more awake.\n"
              "As you lift the mug, you notice a second sticky note stuck under it."),
    "again": "The mug is empty. You drank 11-hour-old coffee. Be proud? No.",
    "default": "You can't drink that. Please don't try.",
}

MOVE = {
    "mug": "You lift the mug. Underneath it there's a second sticky note!",
    "mug_again": "You lift the mug again. Just a coffee ring now.",
    "door": "You push. You pull. The door is electronically locked and unimpressed.",
    "desk": "Too heavy. Also, the scraping noise would wake the security guard.",
    "chair": "Wheee. You spin in the chair. Productivity: unchanged.",
    "default": "You nudge the {obj}. Nothing interesting happens.",
}

GO = {
    "door": "The door is locked. The keypad next to it blinks red.",
    "window": "Third floor. No.",
    "default": "You pace around the lab. Good cardio. Still locked in, though.",
}

USE = {
    "laptop_dead": "It's dead. Deader than your motivation in week 10.",
    "laptop_login": "It wants a password. Try: password <word>",
    "laptop_done": "You've done what you came to do. Don't tempt fate.",
    "keypad": "The keypad wants a 4-digit code. Type it like: enter <code> on door",
    "default": "You can't figure out how to use the {obj}{target}.",
}

REMEMBER = {
    "nothing": "You remember... absolutely nothing. It's 3 AM.",
    "header": "You rub your eyes and try to remember:",
    "submit_early": "You remember you need to submit the project. First you need a working, logged-in laptop.",
    "submit_now": "Right! The project! It's sitting on your desktop, waiting to be submitted.",
    "submit_done": "You already submitted it. Look at you, being responsible.",
    "other": "You try to remember '{what}'... nothing. It's 3 AM.",
    "not_yet": "You try to remember anything about the {topic}... nothing yet. Keep exploring.",
}

# 'remember <topic>' -> which journal clues to show (in this order).
REMEMBER_TOPICS = {
    "code": ["code"],
    "door": ["code"],
    "keypad": ["code"],
    "password": ["login", "note"],
    "note": ["note"],
    "monitor": ["note"],
    "mug_note": ["mug_note"],
    "mug": ["mug_note"],
    "charger": ["charger"],
    "backpack": ["backpack", "charger"],
    "desk": ["backpack"],
    "laptop": ["laptop", "login"],
    "project": ["code"],
}

# Clues recorded in the journal (shown by 'remember').
JOURNAL = {
    "backpack": "Your backpack was under the desk.",
    "charger": "The charger was in your backpack.",
    "laptop": "The laptop works once it's plugged in.",
    "note": "Sticky note on the monitor: 'password: the tool you love to hate'.",
    "mug_note": "Note under the mug: 'Time flies like an arrow; your deadline flies like a Boeing at 8:00 AM.'",
    "login": "The password was 'flex'. Of course it was.",
    "code": "The portal gave you the door exit code: " + EXIT_CODE + ".",
}

INVENTORY_EMPTY = "You are carrying: nothing. Just regret and a keyboard imprint."
INVENTORY = "You are carrying: {items}."

TIME = "It is {time}. {left}"
TIME_LEFT = "{h}h {m:02d}m until the deadline."
TIME_LATE = "The deadline passed {m} minutes ago. The portal still accepts uploads until the professor wakes up."

SCORE = "Commands used: {commands}. Hints used: {hints}. Current rating: {rating}."
RATINGS = [  # (max hints, title)
    (0, "Regex Wizard"),
    (2, "Competent Tokenizer"),
    (5, "Assisted Automaton"),
    (10**9, "Hint-Driven Developer"),
]

WIN = """\
The keypad turns green. *click* The door swings open.

You step into the hallway as the first light of sunrise hits the windows.
Your project is submitted. You are free. You will sleep for 14 hours.

================ YOU ESCAPED ================
Time taken:     {real_time} (in-game clock: {game_time})
Hints used:     {hints}
Commands used:  {commands}
Rating:         {rating}
============================================="""

# --------------------------------------------------------------------------
# Hints: three tiers per stage (nudge, clearer, direct)
# --------------------------------------------------------------------------
# Stage keys match game.engine.Stage names. Tier 3 of FIND_CHARGER is chosen
# by the engine from DIRECT_FIND_CHARGER, because that stage has sub-steps.

HINTS = {
    "WAKE_UP": [
        "You just woke up. Maybe get your bearings first.",
        "Your eyes still work. Use them on the room.",
        "Try: look around",
    ],
    "FIND_CHARGER": [
        "Your laptop is dead, and your backpack isn't on the desk...",
        "Have you looked *under* things?",
        None,  # filled in from DIRECT_FIND_CHARGER
    ],
    "POWER_LAPTOP": [
        "You have a charger. Your laptop has a hunger.",
        "Chargers work best when connected to the thing that is dead.",
        "Try: use charger on laptop",
    ],
    "LOGIN": [
        "The laptop wants a password. Past-you left a note on the monitor.",
        "Read the sticky note. Which tool from this course do you love to hate? Think lab 3.",
        "Try: password flex",
    ],
    "SUBMIT": [
        "You're logged in. A file on the desktop is practically begging for attention.",
        "The deadline is 8:00 AM. What do you do with a finished project?",
        "Try: submit project",
    ],
    "ESCAPE": [
        "The portal told you something useful. Try 'remember'.",
        "That 4-digit code belongs on a keypad. Like the one by the door.",
        "Try: enter " + EXIT_CODE + " on door",
    ],
    "DONE": [
        "You won. The only hint left: go to sleep. In a bed this time.",
    ] * 3,
}

DIRECT_FIND_CHARGER = {
    "find_backpack": "Try: look under desk",
    "open_backpack": "Try: open backpack",
    "take_charger": "Try: take charger",
}
