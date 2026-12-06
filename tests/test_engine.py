"""Engine tests: the golden path, wrong-order paths, hints, clock, journal."""

import random
import unittest

from game import content
from game.engine import Game, Stage


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def new_game():
    clock = FakeClock()
    return Game(clock=clock, rng=random.Random(0)), clock


GOLDEN_PATH = [
    ("look around", Stage.FIND_CHARGER),
    ("look under desk", Stage.FIND_CHARGER),
    ("open backpack", Stage.FIND_CHARGER),
    ("take charger", Stage.POWER_LAPTOP),
    ("use charger on laptop", Stage.LOGIN),
    ("read sticky note", Stage.LOGIN),
    ("password flex", Stage.SUBMIT),
    ("submit project", Stage.ESCAPE),
    ("enter 7316 on door", Stage.DONE),
]


class TestGoldenPath(unittest.TestCase):
    def test_golden_path(self):
        game, clock = new_game()
        self.assertEqual(game.stage, Stage.WAKE_UP)
        for command, expected in GOLDEN_PATH:
            clock.now += 15
            game.handle(command)
            self.assertEqual(game.stage, expected, command)
        self.assertTrue(game.finished)
        self.assertEqual(game.hints_used, 0)
        self.assertEqual(game.commands_used, len(GOLDEN_PATH))

    def test_golden_path_alternative_phrasings(self):
        game, _ = new_game()
        for command in ["L", "check under the table", "unzip my bag", "grab the power cable",
                        "plug the charger into the computer", "type FLEX into the laptop",
                        "run submit_project", "7-3-1-6"]:
            game.handle(command)
        self.assertTrue(game.finished)

    def test_win_message_and_stats(self):
        game, clock = new_game()
        for command, _ in GOLDEN_PATH[:-1]:
            game.handle(command)
        game.hint()
        clock.now += 200
        messages = game.respond("enter 7316 on door")
        self.assertEqual(messages[-1].kind, "win")
        text = messages[-1].text
        self.assertIn("YOU ESCAPED", text)
        self.assertIn("3m 20s", text)
        self.assertIn("Hints used:     1", text)
        # Input after winning does nothing harmful.
        self.assertEqual(game.handle("look"), content.ALREADY_WON)

    def test_bare_flex_logs_in_only_at_login_stage(self):
        game, _ = new_game()
        out = game.respond("flex")
        self.assertEqual(out[0].kind, "egg")  # wrong time -> trauma joke
        for command, _ in GOLDEN_PATH[:5]:
            game.handle(command)
        self.assertEqual(game.stage, Stage.LOGIN)
        game.handle("flex")
        self.assertTrue(game.logged_in)


class TestWrongOrder(unittest.TestCase):
    """Doing a later step too early gives a specific message, never 'unknown'."""

    def assertSays(self, game, command, expected):
        self.assertEqual(game.handle(command), expected, command)

    def test_early_actions(self):
        game, _ = new_game()
        self.assertSays(game, "enter 1234 on door", content.CODE["unknown"])
        self.assertSays(game, "enter 7316 on door", content.CODE["lucky_guess"])
        self.assertSays(game, "submit project", content.SUBMIT["dead"])
        self.assertSays(game, "password flex", content.LOGIN["dead_flex"])
        self.assertSays(game, "use charger on laptop", content.POWER["no_charger"])
        self.assertSays(game, "take charger", content.DESCRIBE["charger_unknown"])
        self.assertSays(game, "take backpack", content.TAKE["backpack_missing"])
        self.assertSays(game, "open backpack", content.OPEN["backpack_missing"])
        self.assertSays(game, "look at laptop", content.DESCRIBE["laptop_dead"])
        self.assertSays(game, "open door", content.OPEN["door"])
        self.assertEqual(game.stage, Stage.FIND_CHARGER)  # only the 'look' advanced it

    def test_charger_in_closed_bag(self):
        game, _ = new_game()
        game.handle("look under desk")
        self.assertSays(game, "take charger", content.TAKE["charger_in_closed_bag"])

    def test_submit_before_login(self):
        game, _ = new_game()
        for command, _ in GOLDEN_PATH[:5]:
            game.handle(command)
        self.assertSays(game, "submit project", content.SUBMIT["locked"])

    def test_wrong_passwords(self):
        game, _ = new_game()
        for command, _ in GOLDEN_PATH[:5]:
            game.handle(command)
        self.assertSays(game, "password hunter2", content.LOGIN["wrong_no_note"])
        game.handle("read note")
        self.assertSays(game, "password hunter2", content.LOGIN["wrong"])
        self.assertSays(game, "password bison", content.LOGIN["wrong_tool"])
        self.assertSays(game, "password 123456", content.LOGIN["wrong_weak"])
        self.assertSays(game, "enter flex on door", content.LOGIN["wrong_target_door"])
        self.assertSays(game, "login", content.LOGIN["empty"])
        self.assertFalse(game.logged_in)

    def test_codes_after_submit(self):
        game, _ = new_game()
        for command, _ in GOLDEN_PATH[:-1]:
            game.handle(command)
        self.assertSays(game, "enter 1111 on door", content.CODE["wrong"])
        self.assertSays(game, "enter 73 on door", content.CODE["bad_length"].format(n=2))
        self.assertSays(game, "enter 7316 on window", content.CODE["wrong_target"].format(obj="window"))
        self.assertFalse(game.finished)
        game.handle("unlock door with code 7316")
        self.assertTrue(game.finished)

    def test_double_actions(self):
        game, _ = new_game()
        for command, _ in GOLDEN_PATH[:-1]:
            game.handle(command)
        self.assertSays(game, "take charger", content.TAKE["charger_have"])
        self.assertSays(game, "use charger on laptop", content.POWER["already"])
        self.assertSays(game, "password flex", content.LOGIN["already"])
        self.assertSays(game, "submit project", content.SUBMIT["already"])


class TestHints(unittest.TestCase):
    def test_tiers_cap_and_reset(self):
        game, _ = new_game()
        self.assertTrue(game.hint().startswith("[hint 1/3]"))
        self.assertTrue(game.hint().startswith("[hint 2/3]"))
        self.assertEqual(game.hint(), "[hint 3/3] Try: look around")
        self.assertTrue(game.hint().startswith("[hint 3/3]"))  # capped
        self.assertTrue(game.hints_exhausted)
        self.assertEqual(game.hints_used, 4)
        game.handle("look")  # stage advances -> tiers reset
        self.assertFalse(game.hints_exhausted)
        self.assertTrue(game.hint().startswith("[hint 1/3]"))

    def test_find_charger_direct_hint_follows_substep(self):
        game, _ = new_game()
        game.handle("look")
        game.hint(), game.hint()
        self.assertEqual(game.hint(), "[hint 3/3] Try: look under desk")
        game.handle("look under desk")
        self.assertEqual(game.hint(), "[hint 3/3] Try: open backpack")
        game.handle("open backpack")
        self.assertEqual(game.hint(), "[hint 3/3] Try: take charger")

    def test_every_stage_has_three_tiers(self):
        for stage in Stage:
            self.assertEqual(len(content.HINTS[stage.name]), 3, stage)

    def test_hint_command_is_styled(self):
        game, _ = new_game()
        messages = game.respond("hint")
        self.assertEqual(messages[0].kind, "hint")

    def test_confusion_hint_after_three_misses(self):
        game, _ = new_game()
        self.assertEqual(len(game.respond("florp")), 1)
        self.assertEqual(len(game.respond("blargh")), 1)
        messages = game.respond("zzzzk qq")
        self.assertEqual(messages[-1].kind, "hint")
        self.assertEqual(game.hints_used, 1)
        # Counter resets after the nudge and after any recognised command.
        game.respond("florp")
        game.respond("look")
        game.respond("florp")
        self.assertEqual(len(game.respond("florp")), 1)

    def test_empty_input_does_nothing(self):
        game, _ = new_game()
        for _ in range(5):
            self.assertEqual(game.respond("   "), [])
        self.assertEqual(game.commands_used, 0)
        self.assertEqual(game.hints_used, 0)

    def test_too_long_input(self):
        game, _ = new_game()
        self.assertEqual(game.handle("a" * 501), content.TOO_LONG)

    def test_progress_counter(self):
        game, _ = new_game()
        game.handle("dance")
        self.assertEqual(game.progress_count, 0)
        game.handle("look")
        self.assertEqual(game.progress_count, 1)


class TestJournalAndMeta(unittest.TestCase):
    def test_remember_empty_and_filled(self):
        game, _ = new_game()
        self.assertEqual(game.handle("remember"), content.REMEMBER["nothing"])
        game.handle("look under desk")
        self.assertIn(content.JOURNAL["backpack"], game.handle("remember"))

    def test_remember_topic(self):
        game, _ = new_game()
        self.assertIn("nothing yet", game.handle("remember code"))
        for command, _ in GOLDEN_PATH[:-1]:
            game.handle(command)
        for question in ["remember code", "Remember the exit code!", "remember door",
                         "recall what the code was"]:
            with self.subTest(question=question):
                out = game.handle(question)
                self.assertIn(content.JOURNAL["code"], out)
                self.assertNotIn(content.JOURNAL["charger"], out)  # only the relevant clue
        out = game.handle("remember password")
        self.assertIn(content.JOURNAL["login"], out)
        self.assertIn(content.JOURNAL["note"], out)
        self.assertIn(content.JOURNAL["charger"], game.handle("remember where the charger was"))
        self.assertIn("nothing yet", game.handle("remember mug note"))
        self.assertIn("'banana'", game.handle("remember banana"))

    def test_remember_to_submit_is_a_hint(self):
        game, _ = new_game()
        messages = game.respond("remember to submit")
        self.assertEqual(messages[0].kind, "hint")
        self.assertEqual(game.hints_used, 1)

    def test_mug_note_ways(self):
        for command in ["look under mug", "lift the mug", "take mug", "drink coffee", "move mug aside"]:
            with self.subTest(command=command):
                game, _ = new_game()
                out = game.handle(command)
                self.assertIn("Boeing", out)
                self.assertTrue(game.mug_note_found)
                self.assertIn(content.JOURNAL["mug_note"], game.journal)

    def test_second_note_teaser_before_found(self):
        game, _ = new_game()
        self.assertIn("mugs keep secrets", game.handle("read the second note"))

    def test_clock(self):
        game, clock = new_game()
        self.assertEqual(game.handle("time"), "It is 3:00 AM. 5h 00m until the deadline.")
        clock.now += 14  # 14 real seconds = 7 in-game minutes
        self.assertEqual(game.handle("time"), "It is 3:07 AM. 4h 53m until the deadline.")
        clock.now += 600  # way past the deadline
        self.assertIn("deadline passed", game.handle("time"))

    def test_inventory_and_score(self):
        game, _ = new_game()
        self.assertEqual(game.handle("i"), content.INVENTORY_EMPTY)
        for command, _ in GOLDEN_PATH[:4]:
            game.handle(command)
        self.assertIn("charger", game.handle("inventory"))
        self.assertIn("Regex Wizard", game.handle("score"))

    def test_quit_sets_flag(self):
        game, _ = new_game()
        game.handle("quit")
        self.assertTrue(game.quit_requested)

    def test_unknown_object(self):
        game, _ = new_game()
        self.assertIn("'banana'", game.handle("take banana"))


if __name__ == "__main__":
    unittest.main()
