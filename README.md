# Voyamesh Travel Planner

**Voyamesh Systems** · CMPSC 460: Principles of Programming Languages · Penn State Abington · Fall 2026
Anatoly Barabanov, CEO / Software Architect

An AI-enabled travel planner that keeps flights, hotels, the itinerary, the budget and activities in one
connected trip, and previews what every change affects before it is saved.
*AI interprets. Code computes. People decide.*

- Live app: https://voyamesh.streamlit.app (demo login `demo@voyamesh.com` / `voyamesh-demo`)

## Four paradigms

| Paradigm | Where | Language |
|---|---|---|
| Imperative | Create Trip workflow, budget service, Change Engine (`views/create_trip.py`, `services/`) | Python |
| Object-oriented | `Trip`, `ItineraryPlan`, `Traveler`, `Activity` (`models.py`); AI providers | Python |
| Functional | Recommendation engine and the two DSL interpreters (`racket/`) | Racket |
| Declarative | Schema and queries (`database.py`) | SQL (SQLite) |

Racket DSLs: `racket/DSL_1.rkt` (Trip Preference DSL) and `racket/DSL_2.rkt` (Itinerary Rules DSL).

## Run it

Requires Python 3.10+ and [Racket](https://racket-lang.org) 8+ on the PATH (without Racket the app
uses a Python fallback and says so).

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python seed_demo.py              # demo account and trips (--reset restores them)
python -m streamlit run app.py
```

Live AI is optional: without a key the AI features run in offline mode. To use a model, create
`.streamlit/secrets.toml` with `ANTHROPIC_API_KEY = "..."` (or `OPENAI_API_KEY`). Never commit it.

## Tests

```bash
python -m unittest discover -s tests     # 199 Python tests
raco test racket/                         # 30 rackunit checks
python tools/collect_evidence.py          # saves all outputs to evidence/
```

Full documentation is in the project report (Requirement C, "How to Run the Application").
