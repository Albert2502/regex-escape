"""One test class per regex in game/parser.py, including edge cases."""

import unittest

from game import parser
from game.parser import Command, canonical_noun, extract_code, normalize, parse


class ParseHelpers:
    def assertParses(self, text, verb, **fields):
        cmd = parse(text)
        self.assertEqual(cmd.verb, verb, f"{text!r} -> {cmd}")
        for name, value in fields.items():
            self.assertEqual(getattr(cmd, name), value, f"{text!r}: {name} -> {cmd}")
        return cmd

    def assertTable(self, rows):
        for text, verb, fields in rows:
            with self.subTest(text=text):
                self.assertParses(text, verb, **fields)


class TestNormalization(unittest.TestCase, ParseHelpers):
    """RE_APOSTROPHE, RE_PUNCT, RE_FILLER, RE_WHITESPACE."""

    def test_politeness_and_case(self):
        self.assertEqual(normalize("Please could you TAKE the charger??"), "take charger")
        self.assertParses("Please could you TAKE the charger??", "take", obj="charger")

    def test_whitespace_and_tabs(self):
        self.assertEqual(normalize("\t  look   AROUND!!  \n"), "look around")

    def test_trailing_punctuation(self):
        self.assertEqual(normalize("open backpack..."), "open backpack")

    def test_filler_anywhere(self):
        self.assertEqual(normalize("I would like to open the bag, please"), "open bag")
        self.assertEqual(normalize("Let's just use my charger on the laptop"), "use charger on laptop")
        self.assertEqual(normalize("I'd like to look"), "look")

    def test_filler_respects_word_boundaries(self):
        # 'the' and 'a' are removed as words only, never inside other words.
        self.assertEqual(normalize("there theme bag"), "there theme bag")

    def test_hyphen_kept_only_between_digits(self):
        self.assertEqual(normalize("7-3-1-6"), "7-3-1-6")
        self.assertEqual(normalize("post-it"), "post it")
        self.assertEqual(normalize("- 7 -"), "7")

    def test_underscore_becomes_space(self):
        self.assertEqual(normalize("run submit_project"), "run submit project")

    def test_empty_and_only_punctuation(self):
        self.assertParses("", "empty")
        self.assertParses("   \t ", "empty")
        self.assertParses("?!?", "unknown")
        self.assertParses("the a an", "unknown")

    def test_too_long(self):
        self.assertParses("look " * 101, "too_long")
        self.assertParses("x" * parser.MAX_INPUT_LENGTH, "unknown")


class TestMeta(unittest.TestCase, ParseHelpers):
    def test_meta_commands(self):
        self.assertTable([
            ("hint", "hint", {}),
            ("HINT!", "hint", {}),
            ("i need a hint", "hint", {}),
            ("give me a clue please", "hint", {}),
            ("help", "help", {}),
            ("what can I do?", "help", {}),
            ("i", "inventory", {}),
            ("inventory", "inventory", {}),
            ("check my inventory", "inventory", {}),
            ("what do I have", "inventory", {}),
            ("time", "time", {}),
            ("what time is it?", "time", {}),
            ("score", "score", {}),
            ("quit", "quit", {}),
            ("credits", "credits", {}),
        ])

    def test_anchors(self):
        self.assertParses("hinted at", "unknown")
        self.assertParses("timeline", "unknown")
        self.assertParses("helpful", "unknown")


class TestRemember(unittest.TestCase, ParseHelpers):
    def test_remember(self):
        self.assertParses("remember", "remember", obj=None)
        self.assertParses("Remember to submit!", "remember", obj="to submit")
        self.assertParses("recall", "remember")
        self.assertParses("remembering", "unknown")

    def test_memory_topic(self):
        cases = {
            "code": "code", "exit code": "code", "what code was": "code", "door code": "code",
            "password": "password", "laptop password": "password", "how to log in": "password",
            "charger": "charger", "where charger was": "charger", "sticky note": "note",
            "door": "door", "banana": None, "encode": None, "passwords": None,
        }
        for what, expected in cases.items():
            with self.subTest(what=what):
                self.assertEqual(parser.memory_topic(what), expected)


class TestEnterCode(unittest.TestCase, ParseHelpers):
    """RE_ENTER_CODE + RE_BARE_CODE + RE_CODE_TOKEN."""

    def test_code_variants(self):
        self.assertTable([
            ("enter 7316 on door", "enter_code", {"code": "7316", "target": "door"}),
            ("type 7316 into the keypad", "enter_code", {"code": "7316", "target": "keypad"}),
            ("input 7 3 1 6 in lock", "enter_code", {"code": "7316", "target": "keypad"}),
            ("punch in 7-3-1-6", "enter_code", {"code": "7316", "target": None}),
            ("dial seven three one six", "enter_code", {"code": "7316"}),
            ("enter the code 7316 on the door", "enter_code", {"code": "7316", "target": "door"}),
            ("enter code is 7316", "enter_code", {"code": "7316"}),
            ("7316", "enter_code", {"code": "7316"}),
            ("7 3 1 6", "enter_code", {"code": "7316"}),
            ("code 7316", "enter_code", {"code": "7316"}),
            ("ENTER 7316 ON DOOR!!!", "enter_code", {"code": "7316"}),
        ])

    def test_wrong_length_is_still_recognised(self):
        self.assertParses("enter 123 on door", "bad_code", code="123")
        self.assertParses("enter 12345 on door", "bad_code", code="12345")
        self.assertParses("1 2", "bad_code", code="12")

    def test_word_digits_not_bare(self):
        # 'one' on its own is not a code: bare codes need numerals.
        self.assertNotEqual(parse("one").verb, "enter_code")

    def test_extract_code(self):
        self.assertEqual(extract_code("7 - 3 one six"), "7316")
        self.assertEqual(extract_code("code 7316"), "7316")
        self.assertEqual(extract_code("someone"), "")  # 'one' inside a word is not a digit
        self.assertEqual(extract_code(None), "")


class TestSubmit(unittest.TestCase, ParseHelpers):
    def test_submit_variants(self):
        self.assertTable([
            ("submit project", "submit", {}),
            ("submit", "submit", {}),
            ("Upload my homework to the portal", "submit", {"target": "portal"}),
            ("hand in the work", "submit", {}),
            ("send it", "submit", {}),
            ("run submit_project", "submit", {}),
            ("double-click submit_project", "submit", {}),
        ])

    def test_submit_boundaries(self):
        self.assertParses("submitted project", "unknown")


class TestLogin(unittest.TestCase, ParseHelpers):
    def test_login_variants(self):
        self.assertTable([
            ("password flex", "login", {"code": "flex"}),
            ("login flex", "login", {"code": "flex"}),
            ("log in with flex", "login", {"code": "flex"}),
            ("type flex on laptop", "login", {"code": "flex", "target": "laptop"}),
            ("enter password FLEX into the computer", "login", {"code": "flex", "target": "laptop"}),
            ("The password is Flex.", "login", {"code": "flex"}),
            ("password: flex", "login", {"code": "flex"}),
            ("login", "login", {"code": None}),
            ("enter password", "login", {"code": None}),
            ("type on laptop", "login", {"code": None, "target": "laptop"}),
            ("enter flex on door", "login", {"code": "flex", "target": "door"}),
        ])

    def test_code_wins_over_login(self):
        self.assertParses("type 7316 on door", "enter_code")


class TestUseOn(unittest.TestCase, ParseHelpers):
    def test_use_on_variants(self):
        self.assertTable([
            ("use charger on laptop", "use", {"obj": "charger", "target": "laptop"}),
            ("plug the charger into my laptop", "use", {"obj": "charger", "target": "laptop"}),
            ("connect power cable to computer", "use", {"obj": "charger", "target": "laptop"}),
            ("put charger in pc", "use", {"obj": "charger", "target": "laptop"}),
            ("plug laptop charger into dead laptop", "use", {"obj": "charger", "target": "laptop"}),
            ("use laptop with charger", "use", {"obj": "laptop", "target": "charger"}),
        ])

    def test_single_use(self):
        self.assertParses("use laptop", "use", obj="laptop", target=None)
        self.assertParses("user laptop", "unknown")


class TestCharge(unittest.TestCase, ParseHelpers):
    def test_charge(self):
        self.assertTable([
            ("charge laptop", "charge", {"obj": "laptop"}),
            ("turn on the computer", "charge", {"obj": "laptop"}),
            ("plug in charger", "charge", {"obj": "charger"}),
            ("charge laptop with charger", "charge", {"obj": "laptop", "target": "charger"}),
        ])


class TestTake(unittest.TestCase, ParseHelpers):
    def test_take_synonyms(self):
        self.assertTable([
            ("take charger", "take", {"obj": "charger"}),
            ("grab the charger", "take", {"obj": "charger"}),
            ("pick up the sticky note", "take", {"obj": "note"}),
            ("pick charger up", "take", {"obj": "charger"}),
            ("get charger", "take", {"obj": "charger"}),
            ("collect backpack", "take", {"obj": "backpack"}),
            ("take out charger", "take", {"obj": "charger"}),
            ("take charger from backpack", "take", {"obj": "charger", "target": "backpack"}),
            ("take the coffee mug", "take", {"obj": "mug"}),
        ])

    def test_take_word_boundaries(self):
        self.assertParses("getting charger", "unknown")
        self.assertParses("takeaway", "unknown")
        self.assertParses("grabbing bag", "unknown")


class TestLook(unittest.TestCase, ParseHelpers):
    def test_look_variants(self):
        self.assertTable([
            ("look", "look", {"prep": None, "obj": None}),
            ("l", "look", {}),
            ("look around", "look", {"prep": "around", "obj": None}),
            ("look at the laptop", "look", {"prep": "at", "obj": "laptop"}),
            ("look under desk", "look", {"prep": "under", "obj": "desk"}),
            ("look underneath the table", "look", {"prep": "underneath", "obj": "desk"}),
            ("look under the coffee mug", "look", {"prep": "under", "obj": "mug"}),
            ("look inside backpack", "look", {"prep": "inside", "obj": "backpack"}),
            ("look in bag", "look", {"prep": "in", "obj": "backpack"}),
            ("look out window", "look", {"prep": "out", "obj": "window"}),
        ])

    def test_look_boundaries(self):
        self.assertParses("lookout", "unknown")
        self.assertParses("looking", "unknown")


class TestExamine(unittest.TestCase, ParseHelpers):
    def test_examine_variants(self):
        self.assertTable([
            ("examine laptop", "examine", {"obj": "laptop"}),
            ("read the sticky note", "examine", {"obj": "note"}),
            ("read post-it", "examine", {"obj": "note"}),
            ("inspect keypad", "examine", {"obj": "keypad"}),
            ("check under desk", "examine", {"prep": "under", "obj": "desk"}),
            ("x door", "examine", {"obj": "door"}),
            ("read the second note", "examine", {"obj": "mug_note"}),
            ("read note under mug", "examine", {"obj": "mug_note"}),
        ])

    def test_examine_needs_object(self):
        self.assertParses("read", "unknown")


class TestOpen(unittest.TestCase, ParseHelpers):
    def test_open(self):
        self.assertTable([
            ("open backpack", "open", {"obj": "backpack"}),
            ("unzip the bag", "open", {"obj": "backpack"}),
            ("unlock door", "open", {"obj": "door"}),
            ("unlock door with code 7316", "open", {"obj": "door", "target": "code 7316"}),
        ])

    def test_open_submit_project_is_submit(self):
        self.assertParses("open submit_project", "submit")


class TestOtherVerbs(unittest.TestCase, ParseHelpers):
    def test_drink_go_move(self):
        self.assertTable([
            ("drink coffee", "drink", {"obj": "mug"}),
            ("sip the cold coffee", "drink", {"obj": "mug"}),
            ("leave", "go", {"obj": None}),
            ("go to the door", "go", {"obj": "door"}),
            ("walk out of lab", "go", {"obj": "room"}),
            ("lift mug", "move", {"obj": "mug"}),
            ("move the mug aside", "move", {"obj": "mug"}),
            ("push door", "move", {"obj": "door"}),
        ])


class TestNouns(unittest.TestCase):
    """NOUN_PATTERNS plus the difflib typo fallback."""

    def test_aliases(self):
        cases = {
            "power cable": "charger", "laptop charger": "charger", "adapter": "charger",
            "computer": "laptop", "pc": "laptop", "login screen": "laptop",
            "sticky note": "note", "post it": "note", "yellow note": "note",
            "second note": "mug_note", "note under mug": "mug_note",
            "coffee": "mug", "cold coffee mug": "mug", "cup": "mug",
            "bag": "backpack", "rucksack": "backpack", "table": "desk",
            "lock": "keypad", "lab door": "door", "white board": "whiteboard",
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(canonical_noun(phrase), expected)

    def test_typo_fallback(self):
        self.assertEqual(canonical_noun("chrager"), "charger")
        self.assertEqual(canonical_noun("labtop"), "laptop")
        self.assertEqual(canonical_noun("stikcy note"), "note")
        self.assertEqual(canonical_noun("backpak"), "backpack")
        self.assertEqual(parse("take the chrager").obj, "charger")

    def test_no_false_positives(self):
        # 'doorstep' must not become 'door' (word boundary + fuzzy cutoff).
        self.assertEqual(canonical_noun("doorstep"), "doorstep")
        self.assertEqual(canonical_noun("banana"), "banana")
        self.assertEqual(canonical_noun("bat"), "bat")  # short words are never fuzzed
        self.assertIsNone(canonical_noun(None))
        self.assertIsNone(canonical_noun("   "))


class TestCommandShape(unittest.TestCase):
    def test_raw_is_preserved(self):
        cmd = parse("  Take THE Charger ")
        self.assertIsInstance(cmd, Command)
        self.assertEqual(cmd.raw, "  Take THE Charger ")
        self.assertEqual(cmd.pattern, "RE_TAKE")

    def test_every_grammar_pattern_is_anchored_and_named(self):
        for name, pattern, _ in parser.GRAMMAR:
            with self.subTest(name=name):
                self.assertIs(getattr(parser, name), pattern)
                self.assertIn("^", pattern.pattern)
                self.assertIn("$", pattern.pattern)


if __name__ == "__main__":
    unittest.main()
