"""
Testing evidence for the four paradigm prototypes (Step 6, Requirement A)
and a check that the submitted DSL files match the app's interpreters.
"""

import os
import shutil
import subprocess
import unittest

from prototypes.declarative_prototype import run as run_sql
from prototypes.imperative_prototype import validate_trip
from prototypes.oop_prototype import Activity, Traveler, Trip

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACKET = shutil.which("racket") or (
    r"C:\Program Files\Racket\racket.exe"
    if os.path.exists(r"C:\Program Files\Racket\racket.exe") else None
)


class TestImperativePrototype(unittest.TestCase):

    def test_all_activities_fit(self):
        result = validate_trip("Rome", 2500, 900, 800, [
            {"name": "A", "cost": 80}, {"name": "B", "cost": 60}, {"name": "C", "cost": 120},
        ])
        self.assertEqual(result["total_trip_cost"], 1960)
        self.assertEqual(result["remaining_budget"], 540)
        self.assertEqual(result["approved_activities"], ["A", "B", "C"])
        self.assertEqual(result["budget_status"], "WITHIN BUDGET")

    def test_activity_rejected_when_budget_runs_out(self):
        result = validate_trip("Tight", 1800, 900, 800, [
            {"name": "Gelato", "cost": 40}, {"name": "Food Tour", "cost": 70},
        ])
        self.assertEqual(result["approved_activities"], ["Gelato"])
        self.assertEqual(result["rejected_activities"], ["Food Tour"])
        self.assertEqual(result["remaining_budget"], 60)

    def test_order_matters(self):
        # The limitation: processing order changes the outcome.
        first = validate_trip("T", 1800, 900, 800, [{"name": "A", "cost": 40}, {"name": "B", "cost": 70}])
        second = validate_trip("T", 1800, 900, 800, [{"name": "B", "cost": 70}, {"name": "A", "cost": 40}])
        self.assertNotEqual(first["approved_activities"], second["approved_activities"])


class TestOOPPrototype(unittest.TestCase):

    def setUp(self):
        self.traveler = Traveler("Toli", 2500)
        self.trip = Trip("Rome", self.traveler, hotel_cost=900, flight_cost=800)
        for name, cost in [("A", 80), ("B", 60), ("C", 120)]:
            self.trip.add_activity(Activity(name, cost))

    def test_totals(self):
        self.assertEqual(self.trip.calculate_total_cost(), 1960)
        self.assertEqual(self.trip.remaining_budget(), 540)
        self.assertTrue(self.trip.is_within_budget())

    def test_encapsulation(self):
        self.traveler.set_budget(-5)
        self.assertEqual(self.traveler.get_budget(), 2500)
        self.assertFalse(hasattr(self.traveler, "__total_budget"))

    def test_relationship(self):
        self.traveler.set_budget(1900)
        self.assertFalse(self.trip.is_within_budget())


class TestDeclarativePrototype(unittest.TestCase):

    def test_queries(self):
        history, food, per_category = run_sql()
        self.assertEqual([row[0] for row in history], ["Vatican Museums", "Colosseum Tour"])
        self.assertEqual([row[0] for row in food], ["Cooking Class"])
        self.assertEqual(per_category, [("art", 1, 35.0), ("food", 3, 75.0), ("history", 4, 68.75)])


@unittest.skipUnless(RACKET, "Racket is not installed")
class TestFunctionalPrototype(unittest.TestCase):

    def test_rackunit_and_output(self):
        path = os.path.join(ROOT, "prototypes", "functional_prototype.rkt")
        result = subprocess.run([RACKET, path], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('("Vatican Museums" "Colosseum Tour")', result.stdout)
        self.assertIn('("Cooking Class")', result.stdout)


class TestSubmittedDSLFiles(unittest.TestCase):

    def check_copy(self, submitted, original):
        with open(os.path.join(ROOT, "racket", original), encoding="utf-8") as handle:
            original_body = handle.read().split("\n", 1)[1]
        with open(os.path.join(ROOT, "racket", submitted), encoding="utf-8") as handle:
            submitted_text = handle.read()
        self.assertTrue(submitted_text.startswith("#lang racket\n"))
        self.assertTrue(
            submitted_text.endswith(original_body),
            f"{submitted} no longer matches racket/{original}",
        )

    def test_dsl_1_matches_trip_preference_dsl(self):
        self.check_copy("DSL_1.rkt", "trip_preference_dsl.rkt")

    def test_dsl_2_matches_itinerary_rules_dsl(self):
        self.check_copy("DSL_2.rkt", "itinerary_rules_dsl.rkt")
