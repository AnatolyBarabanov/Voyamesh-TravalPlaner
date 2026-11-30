# Voyamesh — AI Integrations + Restyle

## New: the two Step 5 AI integrations

| File | Purpose |
|---|---|
| `ai/ai_provider.py` | The only code that talks to an AI service. Anthropic, OpenAI, or **Offline mode** (no key needed). |
| `ai/company_structuring_assistant.py` | **AI #1.** *Feature Plan* mode (feature → components, departments, steps, tests, risks, paradigms) and *Company Organization* mode (question → responsible departments, collaboration, human review). |
| `ai/company_knowledge.py` | The Step 5 departments, collaborations, AI agents, and the real app components. AI output is checked against these names. |
| `ai/dsl_racket_builder.py` | **AI #2.** Plain language → Trip Preference DSL / Itinerary Rules DSL. Also checks and explains pasted DSL code. |
| `views/ai_tools.py` | AI Assistant page (sidebar → AI Assistant): both tools plus an Activity Log. |
| `tests/test_ai_tools.py` | 63 tests: normal input, invalid input, malformed AI output, unsupported DSL commands, malicious AI output, provider failure, database ownership. |

### DSL Racket Builder security flow

```
Plain language → AI candidate → Python tokenizer (only ( ) symbols numbers "strings")
→ grammar check for ONE DSL → program re-printed from the parsed tree
→ preview → user approves → existing Racket runner (stdin) → optional "Apply to Trip"
```

The AI's text is never executed or forwarded. `#lang`, `(define …)`, `(system …)`,
quotes, nested lists, and unknown commands are rejected before Racket is involved.

### Human approval and audit trail

* Company Structuring Assistant: **Approve & Save** / **Reject** (decision by the CEO / Software Architect).
* DSL Racket Builder: **Approve & Run in Racket**, then **Apply to Trip** only after a confirmation checkbox.
  Applying changes only the commands written in the program.
* Every request is stored in the new `ai_activity_log` table (prompt, raw AI output,
  validated result, decision), as the Paradigm Auditing Department requires.

### Using a live AI model (optional)

Without a key, both tools use their offline logic. To use a model, set either
environment variables or `.streamlit/secrets.toml`:

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
# or: OPENAI_API_KEY = "sk-..."
# optional: VOYAMESH_AI_MODEL = "model-name"
```

## Restyle (matches the design mockup)

* `styles.py` — parchment + burgundy palette, Playfair Display / Inter, matching dark theme.
* `ui_components.py` — page headers, status pills, Create Trip stepper, destination covers.
  Covers draw a skyline per city. Put photos in `assets/destinations/<city>.jpg`
  (e.g. `rome.jpg`, `new-york.jpg`) and `assets/login.jpg` to use real images instead.
* `app.py` — login hero with Log In / Create Account tabs; sidebar brand block,
  icon navigation with active highlight, **AI Assistant** entry, user chip; My Trips cards;
  trip workspace header with cover.
* `views/dashboard.py` — "Welcome back", trip search, trip cards with progress,
  Trip Health trip picker, Explore Destinations (pre-fills Create Trip).
* `views/create_trip.py` — numbered stepper; "Next: Budget →" style buttons.

## Fixes

* `services/preference_dsl_service.py` — Create Trip stores the pace as "Busy",
  which the DSL bridge silently turned into `balanced`. It now becomes `active`.
* `database.py` — `update_trip_fields` (whitelisted columns, owner check),
  AI activity log functions; migration helper now closes its connection.
* Added `tests/__init__.py` so `python -m unittest discover -s tests -t .` works.

## Requirements

`streamlit>=1.40` (Material icons, `vertical_alignment`, per-key CSS classes) and `requests`.

---

# Round 2 — Trip pages, Ask Voyamesh, demo

## New: Ask Voyamesh (trip tab)

`ai/ask_voyamesh.py` + `views/ask_voyamesh.py`. A traveler asks about one trip:
cheaper alternatives, indoor options, why a day is crowded, what happens if a plan moves,
making a day more relaxed, budget left, and suggestions for a free day.

* The AI (or offline parser) only interprets the question (intent, plan, day, time) and may
  only name plans and dates that exist in the trip. Every number comes from SQLite and the Change Engine.
* Suggestions open the EXISTING screens: swap/move → Itinerary Change Preview (Apply,
  change history, Undo); add → Explore's Add-to-Trip confirmation. Protected plans are never moved.
* Questions and answers are logged in the AI activity log.
* `tests/test_ask_voyamesh.py` — 22 tests.

## Trip pages restyled

* Overview — stat tiles, day-by-day tiles, Up next, Trip Health, budget donut, bookings, protected plans, preferences + rules.
* Itinerary — day picker buttons with item counts, timeline cards with category colors and lock badges, day summary.
* Explore — filter bar, 2-column activity cards with Top pick labels and a "Why this fits" checklist.
* Budget — donut + legend, reserve-rule status, details in tabs.
* Changes — status tiles and tabs (Needs Attention, Recent, Protected, Resolved).
* Workspace tabs are a pill bar with icons, including Ask Voyamesh.

## Demo account

`python seed_demo.py` (or `--reset`) → log in as demo@voyamesh.com / voyamesh-demo.
The Rome trip is built to show every feature (an over-full Friday, protected bookings, open days, rules).

---

# Round 3 — Step 6–8 deliverables

* `racket/DSL_1.rkt`, `racket/DSL_2.rkt` — the two DrRacket submission files (identical
  interpreters to the app's; `tests/test_prototypes.py` fails if they drift).
* `prototypes/` — the four paradigm prototypes as runnable files;
  their test cases are automated in `tests/test_prototypes.py`.
* **OOP integration (audit finding 1):** `models.py` was not used by the app. Create Trip now
  builds a `Trip` object, calls `Trip.validate()`, and saves `Trip.to_dict()`; the itinerary-rule
  fields were added to `Trip`, plus `Trip.from_row()`. Ask Voyamesh decides which plans may be
  moved with `ItineraryPlan.can_auto_move()`. `tests/test_models.py` (11 tests).
* `docs/architecture.png` — the Requirement D architecture diagram.
* Test suite: 138 tests (131 pass without Racket; 4 need Racket, 3 skip).

---

# Round 4 — Visual upgrade

* `assets/brand/` — the real Voyamesh logo (burgundy and cream versions, full color, browser-tab icon)
  and the Penn State Abington logo.
* Sidebar brand block shows the logo; a Penn State Abington · CMPSC 460 · Fall 2026 tag sits at the
  bottom of the sidebar and on the login screen.
* Login hero: logo above the wordmark and a "mesh" of connected nodes taken from the logo.
* Destination covers: sun glow, clouds, birds, a distant ridge for depth, and the mesh motif.
* My Trips and AI Assistant open with a dark burgundy banner carrying the logo.
* Explore: every activity card has a picture band in its category color with a line icon
  (food, history, museums, nature, art, nightlife, relaxation, shopping, …).
* The browser tab uses the logo instead of ✦.

---

# Round 5 — Activity catalog

* `catalog/activities.csv` — 577 activities in 71 cities and 42 countries (Europe, the Americas, Asia,
  Africa and the Middle East, Oceania). Real attractions; prices and ratings are sample estimates.
  The build steps are in `catalog/tools/build_catalog.py`.
* `database.py` — `load_activity_catalog()` reads the CSV and `seed_activities()` inserts it with
  `INSERT OR IGNORE` on every start, so existing databases get the new cities. `get_destinations()`
  lists every destination with activities.
* Create Trip — Destination is now a list of the catalog destinations, with "Other" for anywhere else.
* Dashboard — Explore Destinations has region tabs (Europe, Americas, Asia, Africa & Middle East,
  Oceania), 6 cities each, and says how many cities and countries have suggestions.
  Regions live in `services/explore_regions.py`.
* The original Rome rows keep their data; the one "Outdoors" activity is now "Nature" so it matches an interest.
* `tests/test_catalog.py` — 12 tests. Suite: 150 tests (143 pass without Racket; 4 need Racket, 3 skip).

---

# Round 6 — Destinations outside (or across) the catalog

* `database.resolve_destination()` matches a trip's destination to the catalog: exact city,
  a whole country ("Japan" → Tokyo, Kyoto, Osaka), country nicknames ("UK", "United States"),
  longer or shorter names ("New York City", "Washington"), and close spellings ("Tokio" → Tokyo).
  "Paris, Texas" does not match Paris, France. `search_trip_activities()` searches every match.
* Explore:
  * Places not in the catalog get a clear message instead of an empty list: suggestions aren't
    available yet, and budget, itinerary, reservations and changes still work. It lists covered
    cities in the same country and the full list of covered places.
  * A likely typo gets a "Did you mean Tokyo, Japan?" button that fixes the trip's destination
    (`update_trip_destination`, owner-checked, separate from the AI-editable fields).
  * Country-wide trips get a City filter and results grouped by city.
* Ask Voyamesh uses the same matching, so it finds activities for "Japan" or "New York City".
* `tests/test_catalog.py` — now 23 tests. Suite: 161 tests (154 pass without Racket; 4 need Racket, 3 skip).

## Round 7 — refreshed look

- Palette: burgundy stays the main color; a teal accent (#1F6F73 light / #63B7B2 dark)
  and a warmer gold were added, and the page background is a little lighter.
- Browser-tab icon (assets/brand/logo_icon.png) now sits on a solid burgundy tile, so it
  is visible in dark-mode browsers as well as light ones.
- Banners show a dashed flight route with a plane and a map pin.
- New line-art illustrations (map, compass, suitcase) in ui_components.py, used for the
  "No trips match" and "No suggestions yet" empty states.
- Photos: drop real photos into assets/destinations/<city>.jpg and assets/login.jpg to
  replace the drawn covers (one image per city slug, for example rome.jpg).

## Round 8 — richer Explore database

- Catalog doubled: 1,137 activities (16+ in each of the 71 cities, 560 new, all real places).
- New columns `best_time` and `tags` (Family friendly, Free, Book ahead, Iconic, Hidden gem,
  Romantic, Active, Rainy day); `price_level` ($/$$/$$$/Free) is computed in SQL.
- Older databases are upgraded automatically (ALTER TABLE + upsert keeps activity ids).
- Explore filters: category, price range, minimum rating, sort (best match, rating, price,
  length), indoor/outdoor, time of day, length and "Good for" tags, plus Reset filters.
  "Best match" is still the Racket ranking; other sorts come from SQL ORDER BY.
- Activity cards show the price level, indoor/outdoor, best time and up to three tags.
- 9 new tests (170 total); catalog/tools/build_catalog.py rebuilds the CSV from catalog/src/.

## Round 9 — floating Ask Voyamesh (9.1: readable button, drawn last so the page never shifts)

- A round "✦ Ask Voyamesh" button sits in the bottom-right corner of every page. It opens a
  small chat window over the page (views/assistant_panel.py). On a trip it answers about that
  trip; on other pages you pick the trip. It shares the chat history with the Ask Voyamesh tab.
- Suggestions still open the normal Change Preview (or Add to Trip) for approval.
- Turn it off with the "Floating assistant" switch in the sidebar. The Ask Voyamesh tab is
  unchanged, and the button hides itself while that tab is open.

## Round 10 — motion and polish (styles.py only)

- Soft gradient page background; content fades and rises in when a page opens.
- Stat cards with a burgundy-to-teal top line and hover lift; covers lift and brighten on hover.
- Trip tabs become one segmented pill bar; the active tab pops in.
- Primary buttons get a gradient and a light sheen on hover; all buttons press in when clicked.
- Gradient progress bars with a slow shimmer; teal focus glow on inputs.
- Banner flight route moves; logos float gently; the Ask Voyamesh button pulses.
- Everything stops for users who turn on "reduce motion". Delete the "MOTION & POLISH"
  block in styles.py to return to the previous look.

## Round 11: web animation effects

Ideas from SVGator's list of website animation effects, done in CSS (no new libraries):

- Ambient background motion: soft colour clouds drift slowly behind every page.
- Animated gradients: a moving brand line across the top of the window; banners shift colour.
- Self-drawing lines: on banners the route draws itself, the pin drops and the plane flies in;
  empty-state illustrations (map, compass, suitcase) sketch themselves and the compass needle swings.
- Expressive type: page titles wipe in; the VOYAMESH wordmark settles into place.
- Faux 3D: destination covers tilt back with a light glare on hover.
- Glassmorphism: frosted top bar and frosted Ask Voyamesh window.
- Brand-coloured skeleton loaders, expander hover, press feedback on checkboxes and toggles.
- (Scroll reveals moved to the motion layer in round 12.)

Files: `styles.py` (the "WEB ANIMATION EFFECTS (round 11)" block) and `ui_components.py`
(class names on the SVG parts so they can be animated). Delete the CSS block to go back to round 10.

## Round 12: motion layer

New file `motion.py`: a small script added to the page once (through an invisible iframe) that
gives the interface motion CSS alone cannot do:

- Stat numbers count up (and count to the new value when they change).
- Destination covers tilt toward the pointer with a moving glare.
- Bordered cards get a soft teal spotlight that follows the pointer.
- Cards below the screen fade up when you scroll to them (all modern browsers).
- Pages and trip tabs slide in when you switch.
- Buttons show a ripple where you click.
- A celebration burst (paper planes and confetti) after a trip is created, an activity is added,
  or a change is applied (`celebrate()` in create_trip.py, explore.py and itinerary.py).
- A plane-around-the-globe loader replaces the spinner in the AI features (`plane_loader`).

Also: the login hero has a plane flying along a dashed route, staggered entrance and twinkling mesh;
drawn covers have drifting clouds, moving birds and a breathing sun.

Safety: the script never adds or removes Streamlit's elements; it only sets data attributes and CSS
variables, updates the text of an existing number, or draws in its own layer. It never moves the
floating assistant and does nothing when "reduce motion" is on. If it fails, the app works the same.
Tests: `tests/test_motion.py` (174 tests in total).

## Round 13: animations that start reliably

- Uses `st.iframe` on new Streamlit versions (no deprecation warning), `components.html` on older ones.
- The hidden iframe no longer reloads on every page switch; Python passes the page, the switch and
  celebrations through a hidden "view|on|burst" line the script reads.
- If the page blocks added scripts, the same code runs from inside the iframe instead.
- New **Animations** switch in the sidebar (on by default). It replaces following the system's
  "reduce motion" setting, which on many Windows PCs is on and silently turned every animation off.
- Browser console shows "[Voyamesh] animations ready" when the script is running.

## Round 14: Paradigm Audit fixes and deployment

- Paradigm Audit of the DSL Racket Builder (November 2026). Exact prompts and the original AI output are
  preserved in `docs/audit/`; `tests/test_dsl_audit.py` (8 tests) replays them.
- `review_request()` reports procedural steps ("loop through", "drop", …) and time-of-day wishes as
  "Not applied", and flags interests, priorities or numbers the request never mentions.
- `match_plan_names()` links protect names to the trip's real plans ("Colosseum Tour" → Colosseum
  Guided Tour); the apply preview shows the match before anything is saved.
- Deployment: `packages.txt` (Racket on Streamlit Community Cloud) and `VOYAMESH_SEED_DEMO` to create
  the demo account on first start.
