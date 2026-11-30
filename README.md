# Voyamesh Travel Planner

**Voyamesh Systems** · *Every Part of Your Journey, Connected.*
CMPSC 460: Principles of Programming Languages · Penn State Abington · Fall 2026

A trip-planning web app that keeps flights, hotels, the daily schedule, the budget and activities in
one connected trip. When a plan changes, the **Change Engine** shows what else is affected before
anything is saved, and AI features help in plain language, under one rule:

> **AI interprets. Code computes. People decide.**

![Architecture](docs/architecture.png)

## Four programming paradigms

| Paradigm | Where | Language |
|---|---|---|
| Imperative | Create Trip workflow, budget checks, Change Engine (`services/`) | Python |
| Object-oriented | `Trip`, `ItineraryPlan`, `Traveler`, `Activity` (`models.py`); AI provider classes | Python |
| Functional | Recommendation ranking and both DSL interpreters (`racket/`) | Racket |
| Declarative | Schema, searches, filters and price level (`database.py`) | SQL (SQLite) |

**Two Racket DSLs:** the Trip Preference DSL (`racket/DSL_1.rkt`) and the Itinerary Rules DSL
(`racket/DSL_2.rkt`).

## Features

- Trips with budget, flights, hotel, reservations and a six-tab workspace: Overview, Itinerary,
  Explore, Budget, Changes and Ask Voyamesh.
- **Explore:** 1,137 activities in 71 cities across 42 countries, with filters for price, rating,
  indoor/outdoor, time of day, length and tags, ranked by Racket with "Why this fits".
- **Change Engine:** previews every edit against the itinerary rules, with change history and undo.
- **Ask Voyamesh:** ask about a trip in plain language from any page (floating window) or its tab.
- **AI Assistant:** Company Structuring Assistant, DSL Racket Builder (with a grammar check that
  rejects unsafe code) and an Activity Log of every AI request.
- Light and dark themes, with animations (turned off when the system asks for reduced motion).

## Run it

Requires Python 3.10+ and, for the Racket features, [Racket](https://racket-lang.org) 8+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python seed_demo.py          # demo account
streamlit run app.py
```

Demo login: `demo@voyamesh.com` / `voyamesh-demo`. Reset the demo trip with
`python seed_demo.py --reset`.

### AI (optional)

Without a key the app runs in **offline mode**, using built-in rules. To use a live model, create
`.streamlit/secrets.toml` (never committed):

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
# or OPENAI_API_KEY = "sk-..."
```

## Deploy a web link (Streamlit Community Cloud)

1. Push this folder to a GitHub repository (the `.gitignore` keeps secrets and the database out).
2. At share.streamlit.io choose **Create app**, pick the repository, and set the main file to `app.py`.
3. `packages.txt` installs Racket on the server, so the Racket engine and both DSLs run there too.
4. In the app's **Settings → Secrets**, add:

   ```toml
   VOYAMESH_SEED_DEMO = "1"            # creates the demo account on first start
   # ANTHROPIC_API_KEY = "sk-ant-..."  # optional: live AI instead of offline mode
   ```

5. Deploy. Log in with `demo@voyamesh.com` / `voyamesh-demo`. The hosted database is reset when the
   app restarts, and the demo account is created again automatically.

## Tests

```bash
python -m unittest discover -s tests
raco test racket/
```

199 Python tests plus 30 rackunit checks. Tests that call the Racket engine need Racket installed.

## Known limitations

- Activity prices, ratings and tags are sample estimates, not live data.
- Explore ranking and both DSLs need Racket 8+ installed; without it those features cannot run.
- Without an API key, AI features use offline rules and understand fewer kinds of questions.
- The hosted (Streamlit Cloud) database resets when the app restarts.
- The demo account's password is public in this README; it is for demonstration only.
- There is no password reset or email verification yet.

## Project layout

```
app.py              Streamlit entry point and navigation
models.py           Domain classes (OOP)
database.py         SQLite schema and queries (declarative)
services/           Budget, Change Engine, recommendations (imperative)
racket/             Recommendation engine and the two DSLs (functional)
ai/                 AI provider, Ask Voyamesh, DSL Builder, Company Assistant
motion.py           Animation layer (counters, tilt, reveals, transitions)
styles.py           Theme and CSS
views/              Pages and tabs
catalog/            Activity catalog (CSV) and its build script
prototypes/         The four paradigm prototypes
tests/              Unit tests
```

Activity prices, ratings and tags are sample estimates for a class project, not live data.
