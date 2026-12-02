# Sign Language Learning App (Phase 1 - MVP, Python + Flask)

A web app for learning Indian Sign Language (ISL) with flashcards and quizzes.
This is Phase 1 (months 1-6) of our 18-month roadmap. It is written in Python with Flask.

## What it can do
- Flashcards (click to flip, "Got it" / "Missed it", show another photo)
- Quiz mode (10 questions, 4 options, score + list of missed signs)
- Category filter: Alphabet, Numbers, Greetings
- Progress tracking saved in a file (`data/progress.json`), no accounts yet
- Daily streak counter
- Spaced repetition (Leitner boxes) - missed signs come back first
- "Only signs due for review" option

## How to run
You need Python 3.9 or newer.

```
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

(Optional) make a virtual environment first:
```
python -m venv venv
venv\Scripts\activate        (Windows)
source venv/bin/activate     (Mac / Linux)
```

## How to run the tests
```
python -m unittest -v
```

## Folder structure
```
app.py                  Flask routes (flashcards, quiz, progress)
progress.py             load/save progress, streak, numbers for the progress page
spaced_repetition.py    Leitner box logic
signs.json              all sign data (id, label, category, images, description)
templates/              Jinja HTML templates
static/style.css        styles
static/signs/           sign photos (3 per letter/number, from the ISL dataset)
data/progress.json      created automatically when you start learning
test_app.py             unit tests
```

## Adding a new sign
Add a new object to `signs.json`:

```
{
  "id": "thank-you",
  "label": "Thank you",
  "category": "greetings",
  "language": "ISL",
  "images": [],
  "emoji": "🤲",
  "description": "how to make the sign"
}
```
If the sign has photos, put them in `static/signs/` and write the paths in `images`
(for example `"signs/A/1.jpg"`).

## Known issues / TODO
- Greetings have no photos yet (the dataset only has letters and numbers), so they use
  emoji + a written description. The descriptions are ASL-style and still need to be
  checked by someone who knows ISL.
- The dataset has no sign for 0.
- No ASL images were in the data we received, so ASL is not covered yet.
- Only one learner per computer (progress is one file). Accounts come in Phase 2.
- The secret key in `app.py` is a placeholder, change it before putting the app online.
