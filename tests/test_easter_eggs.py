"""Easter egg table tests: each egg fires, and none steals a real command."""

import unittest

from game.easter_eggs import EASTER_EGGS, match_easter_egg
from game.engine import Game
from game.parser import parse

EGGS = {
    "xyzzy": "Wrong game, but nice try",
    "sudo open door": "sudoers",
    "rm -rf /": "sysadmin",
    "sudo rm -rf /": "sysadmin",
    "flex": "lab 3",
    "yacc": "Wrong decade",
    "Regular expressions": "two problems",
    "42": "universe",
    "Hello, World!": "does not answer",
    "go back to sleep": "how you got here",
    "take a nap": "how you got here",
    "dance": "security camera",
    "ls -la": "not a shell",
    "cd ..": "not a shell",
    "kick the door": "Your toe",
    "break down door": "Your toe",
    "remember me": "You are a student",
    "remember the alamo": "Wrong game.",
    ":q": "vim",
    "git push": "not a git repository",
    "make": "No rule to make target",
    "call mom": "0%",
    "open sesame": "declines",
    "wait": "deadline doesn't",
    "ping door": "timed out",
    "/summon Herobrine": "Herobrine joined the game.",
    "summon herobrine": "Herobrine joined the game.",
    "Herobrine": "Herobrine joined the game.",
    "Botosani": "little mouse",
    "Botoșani": "little mouse",
    "BOTOȘANI!": "little mouse",
}

# Real game commands that must NOT be swallowed by an egg.
NOT_EGGS = [
    "look", "take charger", "open door", "enter 7316 on door", "punch in 7316 on door",
    "drink coffee", "remember", "remember to submit", "time", "score", "i", "help",
    "password flex", "get charger", "use charger on laptop", "hint",
]


class TestEasterEggs(unittest.TestCase):
    def test_each_egg_fires(self):
        for text, fragment in EGGS.items():
            with self.subTest(text=text):
                response = match_easter_egg(text)
                self.assertIsNotNone(response, text)
                self.assertIn(fragment, response)

    def test_eggs_do_not_steal_commands(self):
        for text in NOT_EGGS:
            with self.subTest(text=text):
                self.assertIsNone(match_easter_egg(text))
                self.assertNotEqual(parse(text).verb, "unknown")

    def test_word_boundaries(self):
        self.assertIsNone(match_easter_egg("flexible"))
        self.assertIsNone(match_easter_egg("sudoku"))
        self.assertIsNone(match_easter_egg("dancer"))
        self.assertIsNone(match_easter_egg("4242"))
        self.assertIsNone(match_easter_egg("summon herobrines"))
        self.assertIsNone(match_easter_egg("botosaniii"))

    def test_table_shape(self):
        self.assertGreaterEqual(len(EASTER_EGGS), 10)
        for pattern, response in EASTER_EGGS:
            self.assertTrue(pattern.pattern.startswith("^"))
            self.assertTrue(response)

    def test_engine_marks_eggs(self):
        game = Game()
        messages = game.respond("xyzzy")
        self.assertEqual(messages[0].kind, "egg")
        # An egg is not a confused command: no confusion hint after three eggs.
        game.respond("dance")
        messages = game.respond("42")
        self.assertEqual(len(messages), 1)


if __name__ == "__main__":
    unittest.main()
