"""
test_app.py - simple tests for the Phase 1 MVP.
Run with:  python -m unittest -v
"""
import os
import tempfile
import time
import unittest
from datetime import date, timedelta

import app as app_module
import progress as prog
import spaced_repetition as sr


class SpacedRepetitionTests(unittest.TestCase):
    def test_right_answer_moves_up_a_box(self):
        card = sr.update_card(None, True)
        self.assertEqual(card["box"], 1)
        self.assertEqual(card["correct"], 1)

    def test_wrong_answer_goes_back_to_box_zero(self):
        card = sr.update_card(None, True)
        card = sr.update_card(card, True)
        card = sr.update_card(card, False)
        self.assertEqual(card["box"], 0)
        self.assertEqual(card["wrong"], 1)

    def test_box_never_goes_over_max(self):
        card = None
        for i in range(20):
            card = sr.update_card(card, True)
        self.assertEqual(card["box"], sr.MAX_BOX)

    def test_missed_sign_is_due_right_away(self):
        now = time.time()
        card = sr.update_card(None, False, now=now)
        signs = [{"id": "a"}, {"id": "b"}]
        due = sr.get_due_signs(signs, {"a": card}, now=now)
        self.assertEqual([s["id"] for s in due], ["a"])  # b was never practiced

    def test_learned_after_box_three(self):
        card = None
        for i in range(3):
            card = sr.update_card(card, True)
        self.assertTrue(sr.is_learned(card))


class StreakTests(unittest.TestCase):
    def test_first_day_is_one(self):
        p = prog.empty_progress()
        prog.update_streak(p, date(2026, 12, 1))
        self.assertEqual(p["streak"], 1)

    def test_same_day_does_not_change_streak(self):
        p = prog.empty_progress()
        prog.update_streak(p, date(2026, 12, 1))
        prog.update_streak(p, date(2026, 12, 1))
        self.assertEqual(p["streak"], 1)

    def test_next_day_adds_one(self):
        p = prog.empty_progress()
        d = date(2026, 12, 1)
        prog.update_streak(p, d)
        prog.update_streak(p, d + timedelta(days=1))
        self.assertEqual(p["streak"], 2)

    def test_missing_a_day_resets(self):
        p = prog.empty_progress()
        d = date(2026, 12, 1)
        prog.update_streak(p, d)
        prog.update_streak(p, d + timedelta(days=1))
        prog.update_streak(p, d + timedelta(days=4))
        self.assertEqual(p["streak"], 1)


class DataTests(unittest.TestCase):
    def test_every_image_exists(self):
        for sign in app_module.SIGNS:
            for path in sign["images"]:
                full = os.path.join(app_module.BASE_DIR, "static", path)
                self.assertTrue(os.path.exists(full), path)

    def test_sign_counts(self):
        counts = {}
        for sign in app_module.SIGNS:
            counts[sign["category"]] = counts.get(sign["category"], 0) + 1
        self.assertEqual(counts, {"alphabet": 26, "numbers": 9, "greetings": 8})


class WebTests(unittest.TestCase):
    def setUp(self):
        # every test gets its own empty progress file
        self.tmp = tempfile.TemporaryDirectory()
        app_module.app.config["PROGRESS_FILE"] = os.path.join(self.tmp.name, "progress.json")
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def load(self):
        return prog.load_progress(app_module.app.config["PROGRESS_FILE"])

    def test_pages_open(self):
        for url in ["/flashcards", "/quiz", "/progress"]:
            self.assertEqual(self.client.get(url, follow_redirects=True).status_code, 200, url)

    def test_flashcard_flow(self):
        self.client.get("/set_filter?category=greetings&next=flashcards")
        for i in range(8):
            page = self.client.get("/flashcards").get_data(as_text=True)
            self.assertIn("Card %d of 8" % (i + 1), page)
            self.assertIn("How do you sign this?", page)
            self.client.get("/flashcards?flip=1")
            self.client.post("/flashcards/answer", data={"correct": "1" if i % 2 == 0 else "0"})
        page = self.client.get("/flashcards").get_data(as_text=True)
        self.assertIn("Deck finished!", page)
        self.assertIn("knew <b>4</b> and missed <b>4</b>", page)
        p = self.load()
        self.assertEqual(p["total_answered"], 8)
        self.assertEqual(p["total_correct"], 4)
        self.assertEqual(p["streak"], 1)

    def test_quiz_flow(self):
        self.client.post("/quiz/start")
        for i in range(10):
            page = self.client.get("/quiz/question").get_data(as_text=True)
            self.assertIn("Question %d of 10" % (i + 1), page)
            # take the first option, whatever it is
            q = None
            with self.client.session_transaction() as s:
                q = s["quiz"]["questions"][i]
            self.client.post("/quiz/answer", data={"option": q["options"][0]})
            self.client.post("/quiz/next")
        page = self.client.get("/quiz/result").get_data(as_text=True)
        self.assertIn("You scored", page)
        p = self.load()
        self.assertEqual(p["quizzes_taken"], 1)
        self.assertEqual(p["total_answered"], 10)

    def test_quiz_right_answer_counts(self):
        self.client.post("/quiz/start")
        with self.client.session_transaction() as s:
            right = s["quiz"]["questions"][0]["sign"]
        self.client.post("/quiz/answer", data={"option": right})
        with self.client.session_transaction() as s:
            self.assertEqual(s["quiz"]["score"], 1)
        # answering the same question again must not count twice
        self.client.post("/quiz/answer", data={"option": right})
        with self.client.session_transaction() as s:
            self.assertEqual(s["quiz"]["score"], 1)

    def test_review_mode_only_shows_due_signs(self):
        # nothing practiced yet -> nothing due
        self.client.get("/set_filter?category=all&review=1&next=flashcards")
        page = self.client.get("/flashcards").get_data(as_text=True)
        self.assertIn("No signs to show here", page)
        # miss one flashcard, then it must be due
        self.client.get("/set_filter?category=greetings&review=0&next=flashcards")
        self.client.get("/flashcards")  # this builds the deck
        self.client.post("/flashcards/answer", data={"correct": "0"})
        self.client.get("/set_filter?category=greetings&review=1&next=flashcards")
        page = self.client.get("/flashcards").get_data(as_text=True)
        self.assertIn("Card 1 of 1", page)

    def test_progress_and_reset(self):
        self.client.post("/flashcards/answer", data={"correct": "1"})  # no deck yet, ignored
        self.client.get("/flashcards")
        self.client.post("/flashcards/answer", data={"correct": "1"})
        page = self.client.get("/progress").get_data(as_text=True)
        self.assertIn("100%", page)
        self.client.post("/progress/reset")
        self.assertEqual(self.load()["total_answered"], 0)


if __name__ == "__main__":
    unittest.main()
