"""
app.py - Sign Language Learning App (Phase 1 MVP)
Flask web app. Run it with:  python app.py
"""
import json
import os
import random

from flask import Flask, redirect, render_template, request, session, url_for

import progress as prog
import spaced_repetition as sr

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.secret_key = "change-this-secret-key"  # TODO: move to an environment variable later
app.config["PROGRESS_FILE"] = os.path.join(BASE_DIR, "data", "progress.json")

# ---------- load the sign data once when the app starts ----------
with open(os.path.join(BASE_DIR, "signs.json"), encoding="utf-8") as f:
    SIGNS = json.load(f)
SIGNS_BY_ID = {s["id"]: s for s in SIGNS}

CATEGORIES = [("all", "All"), ("alphabet", "Alphabet"), ("numbers", "Numbers"), ("greetings", "Greetings")]
QUESTIONS_PER_QUIZ = 10


# ---------- helper functions ----------
def load_progress():
    return prog.load_progress(app.config["PROGRESS_FILE"])


def save_progress(progress):
    prog.save_progress(app.config["PROGRESS_FILE"], progress)


def get_filter():
    """The category and review checkbox the learner picked (kept in the session)."""
    return session.get("category", "all"), session.get("review", False)


def signs_in_category(category):
    if category == "all":
        return SIGNS
    return [s for s in SIGNS if s["category"] == category]


def get_study_signs(progress):
    """Signs for flashcards/quiz: the category, and only the due ones if review is on."""
    category, review_only = get_filter()
    signs = signs_in_category(category)
    if review_only:
        signs = sr.get_due_signs(signs, progress["cards"])
    return signs


@app.context_processor
def inject_globals():
    """Things every template needs (streak, filter buttons, due count)."""
    progress = load_progress()
    category, review_only = get_filter()
    due = sr.get_due_signs(signs_in_category(category), progress["cards"])
    return {
        "streak": progress["streak"],
        "categories": CATEGORIES,
        "category": category,
        "review_only": review_only,
        "due_count": len(due),
    }


# ---------- home + filter ----------
@app.route("/")
def index():
    return redirect(url_for("flashcards"))


@app.route("/set_filter")
def set_filter():
    category = request.args.get("category", session.get("category", "all"))
    if category not in [c[0] for c in CATEGORIES]:
        category = "all"
    session["category"] = category

    review = request.args.get("review")
    if review is not None:
        session["review"] = review == "1"

    # the filter changed, so the old deck / quiz is not valid anymore
    session.pop("deck", None)
    session.pop("quiz", None)

    next_page = request.args.get("next", "flashcards")
    if next_page not in ("flashcards", "quiz"):
        next_page = "flashcards"
    return redirect(url_for(next_page))


# ---------- flashcards ----------
@app.route("/flashcards")
def flashcards():
    if "deck" not in session:
        study_signs = get_study_signs(load_progress())
        ids = [s["id"] for s in study_signs]
        random.shuffle(ids)
        session["deck"] = {"ids": ids, "index": 0, "known": 0, "missed": 0}

    deck = session["deck"]

    if len(deck["ids"]) == 0:
        return render_template("flashcards_empty.html")

    # went through every card
    if deck["index"] >= len(deck["ids"]):
        return render_template("flashcards_done.html", deck=deck)

    sign = SIGNS_BY_ID[deck["ids"][deck["index"]]]
    flipped = request.args.get("flip") == "1"
    try:
        photo = int(request.args.get("photo", 0))
    except ValueError:
        photo = 0

    return render_template("flashcards.html", sign=sign, deck=deck, flipped=flipped, photo=photo)


@app.route("/flashcards/answer", methods=["POST"])
def flashcards_answer():
    deck = session.get("deck")
    if deck is None or deck["index"] >= len(deck["ids"]):
        return redirect(url_for("flashcards"))

    was_correct = request.form.get("correct") == "1"
    sign_id = deck["ids"][deck["index"]]

    progress = load_progress()
    prog.record_answer(progress, sign_id, was_correct)
    save_progress(progress)

    deck["index"] += 1
    if was_correct:
        deck["known"] += 1
    else:
        deck["missed"] += 1
    session["deck"] = deck  # put it back so flask saves the change

    return redirect(url_for("flashcards"))


@app.route("/flashcards/restart")
def flashcards_restart():
    session.pop("deck", None)
    return redirect(url_for("flashcards"))


# ---------- quiz ----------
def make_questions(pool):
    """10 random questions, each with 4 options (1 right + 3 wrong)."""
    picked = random.sample(pool, min(QUESTIONS_PER_QUIZ, len(pool)))
    questions = []
    for sign in picked:
        # wrong answers: try the same category first, else any sign
        others = [s for s in SIGNS if s["id"] != sign["id"] and s["category"] == sign["category"]]
        if len(others) < 3:
            others = [s for s in SIGNS if s["id"] != sign["id"]]
        options = random.sample(others, 3) + [sign]
        random.shuffle(options)
        questions.append({"sign": sign["id"], "options": [o["id"] for o in options]})
    return questions


@app.route("/quiz")
def quiz():
    if "quiz" in session:
        return redirect(url_for("quiz_question"))
    pool = get_study_signs(load_progress())
    return render_template("quiz_start.html", pool_size=len(pool), num_questions=min(QUESTIONS_PER_QUIZ, len(pool)))


@app.route("/quiz/start", methods=["POST"])
def quiz_start():
    pool = get_study_signs(load_progress())
    if len(pool) < 2:
        return redirect(url_for("quiz"))
    session["quiz"] = {"questions": make_questions(pool), "current": 0, "score": 0, "missed": [], "picked": None}
    session.pop("last_result", None)
    return redirect(url_for("quiz_question"))


@app.route("/quiz/question")
def quiz_question():
    q = session.get("quiz")
    if q is None:
        return redirect(url_for("quiz"))

    question = q["questions"][q["current"]]
    sign = SIGNS_BY_ID[question["sign"]]
    options = [SIGNS_BY_ID[i] for i in question["options"]]
    is_last = q["current"] + 1 >= len(q["questions"])

    return render_template("quiz_question.html", q=q, sign=sign, options=options, picked=q["picked"],
                           number=q["current"] + 1, total=len(q["questions"]), is_last=is_last)


@app.route("/quiz/answer", methods=["POST"])
def quiz_answer():
    q = session.get("quiz")
    if q is None or q["picked"] is not None:
        return redirect(url_for("quiz_question"))  # already answered this one

    option_id = request.form.get("option")
    question = q["questions"][q["current"]]
    if option_id not in question["options"]:
        return redirect(url_for("quiz_question"))

    was_correct = option_id == question["sign"]
    q["picked"] = option_id
    if was_correct:
        q["score"] += 1
    else:
        q["missed"].append(question["sign"])
    session["quiz"] = q

    progress = load_progress()
    prog.record_answer(progress, question["sign"], was_correct)
    save_progress(progress)

    return redirect(url_for("quiz_question"))


@app.route("/quiz/next", methods=["POST"])
def quiz_next():
    q = session.get("quiz")
    if q is None or q["picked"] is None:
        return redirect(url_for("quiz_question"))

    if q["current"] + 1 >= len(q["questions"]):
        # that was the last question
        total = len(q["questions"])
        progress = load_progress()
        prog.finish_quiz(progress, q["score"], total)
        save_progress(progress)
        session["last_result"] = {"score": q["score"], "total": total, "missed": q["missed"]}
        session.pop("quiz", None)
        return redirect(url_for("quiz_result"))

    q["current"] += 1
    q["picked"] = None
    session["quiz"] = q
    return redirect(url_for("quiz_question"))


@app.route("/quiz/result")
def quiz_result():
    result = session.get("last_result")
    if result is None:
        return redirect(url_for("quiz"))
    percent = round(result["score"] / result["total"] * 100)
    missed = [SIGNS_BY_ID[i] for i in result["missed"]]
    return render_template("quiz_result.html", result=result, percent=percent, missed=missed)


# ---------- progress ----------
@app.route("/progress")
def progress_page():
    progress = load_progress()
    stats = prog.get_stats(SIGNS, progress)
    return render_template("progress.html", progress=progress, stats=stats)


@app.route("/progress/reset", methods=["POST"])
def progress_reset():
    save_progress(prog.empty_progress())
    for key in ("deck", "quiz", "last_result"):
        session.pop(key, None)
    return redirect(url_for("progress_page"))


if __name__ == "__main__":
    app.run(debug=True)
