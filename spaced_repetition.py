"""
spaced_repetition.py
Simple version of the Leitner box system.

Every sign sits in a box from 0 to 5.
  - right answer -> goes up one box (comes back later)
  - wrong answer -> goes back to box 0 (comes back right away)
The higher the box, the more days we wait before showing it again.
"""
import time

DAYS_FOR_BOX = [0, 1, 2, 4, 7, 14]
MAX_BOX = len(DAYS_FOR_BOX) - 1
ONE_DAY = 24 * 60 * 60  # seconds


def new_card():
    return {"box": 0, "due": 0, "seen": 0, "correct": 0, "wrong": 0}


def update_card(old_card, was_correct, now=None):
    """Gives back a NEW card dictionary with the updated numbers."""
    if now is None:
        now = time.time()

    card = dict(old_card) if old_card else new_card()
    card["seen"] += 1

    if was_correct:
        card["correct"] += 1
        card["box"] = min(card["box"] + 1, MAX_BOX)
    else:
        card["wrong"] += 1
        card["box"] = 0

    card["due"] = now + DAYS_FOR_BOX[card["box"]] * ONE_DAY
    return card


def get_due_signs(signs, cards, now=None):
    """Signs that were practiced before AND are due for review now."""
    if now is None:
        now = time.time()

    due = []
    for sign in signs:
        card = cards.get(sign["id"])
        if card is None:
            continue  # never seen, so nothing to review yet
        if card["due"] <= now:
            due.append(sign)
    return due


def is_learned(card):
    """A sign counts as learned once it reached box 3 or higher."""
    return card is not None and card["box"] >= 3
