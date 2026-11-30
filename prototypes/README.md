# Voyamesh — Four Paradigm Prototypes (Step 6, Requirement A)

Four small proofs of concept for the same problem: **which activities fit a Rome trip's
budget and the traveler's preferences?** They were written before the web application
and each one became a real component of it.

| # | Paradigm | File | Run it | Became in the web app |
|---|---|---|---|---|
| 1 | Imperative | `imperative_prototype.py` | `python prototypes/imperative_prototype.py` | Create Trip workflow, budget service, change application |
| 2 | Object-Oriented | `oop_prototype.py` | `python prototypes/oop_prototype.py` | `models.py` (Traveler, Trip, Activity, ItineraryPlan) |
| 3 | Functional | `functional_prototype.rkt` | Run in DrRacket, or `racket prototypes/functional_prototype.rkt` | `racket/recommendation_engine.rkt` |
| 4 | Declarative | `declarative_prototype.sql` (+ `declarative_prototype.py` runner) | `python prototypes/declarative_prototype.py` | `database.py` SQLite queries |

Testing evidence: `python -m unittest tests.test_prototypes` runs the documented test cases
for all four (the functional one needs Racket; it also has rackunit tests: `raco test prototypes/functional_prototype.rkt`).
