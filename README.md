# Sign Language Learning App (Phase 1 - MVP)

A React web app for learning Indian Sign Language (ISL) with flashcards and quizzes.
This is Phase 1 (months 1-6) of our 18-month roadmap.

## What it can do
- Flashcards (flip card, "Got it" / "Missed it", show another photo)
- Quiz mode (10 questions, 4 options, score + list of missed signs)
- Category filter: Alphabet, Numbers, Greetings
- Progress tracking saved in the browser (localStorage, no accounts yet)
- Daily streak counter
- Spaced repetition (Leitner boxes) - missed signs come back first
- "Only signs due for review" checkbox

## How to run
You need Node.js installed.

```
npm install
npm run dev
```

Then open the link that Vite prints (usually http://localhost:5173).

## Folder structure
```
public/signs/        sign photos (3 per letter/number, from the ISL dataset)
src/data/signs.json  all sign data (id, label, category, images, description)
src/components/      Flashcards, Quiz, Progress, CategoryFilter, SignImage
src/utils/           storage, spaced repetition, dates, shuffle
src/App.jsx          main file, holds the progress state
src/App.css          styles
```

## Adding a new sign
Add a new object to `src/data/signs.json`:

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
If the sign has photos, put them in `public/signs/` and list the paths in `images`.

## Known issues / TODO
- Greetings have no photos yet (the dataset only has letters and numbers), so they use
  emoji + a written description. The descriptions are ASL-style and still need to be
  checked by someone who knows ISL before we use them for real.
- The dataset has no sign for 0.
- No ASL images were in the data we received, so ASL is not covered yet.
- Progress is only on one browser, cross-device sync comes in Phase 2 (Firebase).
- No unit tests yet.
