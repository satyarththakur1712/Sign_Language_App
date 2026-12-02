"""
progress.py
Loads and saves the learner's progress in a JSON file (no accounts yet, that is phase 2).
Also has the streak logic and the numbers for the progress page.
"""
import json
import os
from datetime import date, timedelta

import spaced_repetition as sr


def empty_progress():
    return {
        "cards": {},  # one entry per sign id (see spaced_repetition.new_card)
        "streak": 0,
        "last_day": None,  # "YYYY-MM-DD"
        "quizzes_taken": 0,
        "best_score": 0,  # in percent
        "total_correct": 0,
        "total_answered": 0,
    }


def load_progress(path):
    if not os.path.exists(path):
        return empty_progress()
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError) as err:
        print("could not read progress file:", err)
        return empty_progress()

    # start from an empty one so old files get any new fields
    progress = empty_progress()
    progress.update(saved)
    return progress


def save_progress(path, progress):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(progress, f, indent=2)


def update_streak(progress, today=None):
    """practiced today = same streak, practiced yesterday = +1, else start again at 1"""
    if today is None:
        today = date.today()
    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()

    if progress["last_day"] != today_str:
        if progress["last_day"] == yesterday_str:
            progress["streak"] += 1
        else:
            progress["streak"] = 1
        progress["last_day"] = today_str


def record_answer(progress, sign_id, was_correct, today=None):
    """Called every time the learner answers one sign (flashcard or quiz)."""
    old_card = progress["cards"].get(sign_id)
    progress["cards"][sign_id] = sr.update_card(old_card, was_correct)

    progress["total_answered"] += 1
    if was_correct:
        progress["total_correct"] += 1

    update_streak(progress, today)


def finish_quiz(progress, score, total):
    percent = round(score / total * 100)
    progress["quizzes_taken"] += 1
    progress["best_score"] = max(progress["best_score"], percent)


def get_stats(signs, progress):
    """All the numbers shown on the progress page."""
    cards = progress["cards"]

    if progress["total_answered"] == 0:
        accuracy = 0
    else:
        accuracy = round(progress["total_correct"] / progress["total_answered"] * 100)

    learned = [s for s in signs if sr.is_learned(cards.get(s["id"]))]
    practiced = [s for s in signs if s["id"] in cards]

    category_stats = []
    for name in ["alphabet", "numbers", "greetings"]:
        in_cat = [s for s in signs if s["category"] == name]
        learned_in_cat = [s for s in in_cat if sr.is_learned(cards.get(s["id"]))]
        percent = round(len(learned_in_cat) / len(in_cat) * 100)
        category_stats.append(
            {"name": name, "total": len(in_cat), "learned": len(learned_in_cat), "percent": percent}
        )

    # the 5 signs with the most wrong answers
    weak = [s for s in signs if s["id"] in cards and cards[s["id"]]["wrong"] > 0]
    weak.sort(key=lambda s: cards[s["id"]]["wrong"], reverse=True)
    weak_signs = [{"label": s["label"], "wrong": cards[s["id"]]["wrong"]} for s in weak[:5]]

    return {
        "accuracy": accuracy,
        "learned_count": len(learned),
        "practiced_count": len(practiced),
        "total_signs": len(signs),
        "category_stats": category_stats,
        "weak_signs": weak_signs,
    }
