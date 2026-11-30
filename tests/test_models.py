"""
Tests for the object-oriented domain model (models.py), which the web
app uses in Create Trip (Trip.validate / Trip.to_dict) and Ask Voyamesh
(ItineraryPlan.can_auto_move).
"""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from models import Activity, ItineraryPlan, Traveler, Trip


def rome_trip(**changes):
    values = dict(
        trip_name="Rome Summer Trip", destination="Rome, Italy",
        start_date="2027-06-10", end_date="2027-06-17", travelers=2,
        total_budget=3200, flight_cost=780, accommodation_cost=1050,
        interests=["Food", "History"], travel_pace="Balanced",
        max_daily_activities=3, keep_free_time_hours=2, budget_reserve=300,
    )
    values.update(changes)
    return Trip(**values)


class TestTrip(unittest.TestCase):

    def test_valid_trip(self):
        self.assertEqual(rome_trip().validate(), [])

    def test_validation_messages(self):
        cases = {
            "trip name": dict(trip_name="  "),
            "destination": dict(destination=""),
            "end date": dict(end_date="2027-06-01"),
            "valid start": dict(start_date="not a date"),
            "traveler": dict(travelers=0),
            "Flight cost cannot be negative": dict(flight_cost=-1),
            "at least 1": dict(max_daily_activities=0),
            "reserve cannot be larger": dict(budget_reserve=5000),
        }
        for fragment, change in cases.items():
            errors = rome_trip(**change).validate()
            self.assertTrue(any(fragment in e for e in errors), (fragment, errors))

    def test_budget_methods(self):
        trip = rome_trip()
        trip.add_plan(ItineraryPlan("Colosseum", cost=80))
        trip.add_plan(ItineraryPlan("Pasta class", cost=65))
        self.assertEqual(trip.fixed_costs(), 1830)
        self.assertEqual(trip.itinerary_cost(), 145)
        self.assertEqual(trip.remaining_budget(), 3200 - 1830 - 145)
        self.assertTrue(trip.is_within_budget())

    def test_add_plan_requires_itinerary_plan(self):
        with self.assertRaises(TypeError):
            rome_trip().add_plan({"name": "not an object"})

    def test_remove_plan_respects_protection(self):
        trip = rome_trip()
        locked = ItineraryPlan("Colosseum", plan_id=1)
        locked.protect("Timed entry")
        trip.add_plan(locked)
        trip.add_plan(ItineraryPlan("Walk", plan_id=2))
        self.assertFalse(trip.remove_plan(1))
        self.assertTrue(trip.remove_plan(2))
        self.assertEqual([p.name for p in trip.protected_plans()], ["Colosseum"])

    def test_to_dict_has_every_database_field(self):
        data = rome_trip().to_dict()
        for key in ("trip_name", "destination", "start_date", "end_date", "travelers",
                    "total_budget", "interests", "travel_pace", "prevent_overlaps",
                    "max_daily_activities", "keep_free_time_hours", "budget_reserve"):
            self.assertIn(key, data)
        self.assertEqual(data["max_daily_activities"], 3)
        self.assertEqual(data["budget_reserve"], 300.0)


class TestItineraryPlan(unittest.TestCase):

    def test_protection(self):
        plan = ItineraryPlan("Vatican Museums", start_time="09:30", end_time="12:30")
        self.assertTrue(plan.can_auto_move())
        plan.protect("Booked")
        self.assertFalse(plan.can_auto_move())
        self.assertEqual(plan.protection_reason, "Booked")
        plan.unprotect()
        self.assertTrue(plan.can_auto_move())

    def test_duration_and_from_row(self):
        plan = ItineraryPlan.from_row({
            "id": 7, "trip_id": 1, "name": "Tour", "plan_date": "2027-06-11",
            "start_time": "09:00", "end_time": "11:30", "cost": "80", "protected": 1,
        })
        self.assertEqual(plan.duration_minutes(), 150)
        self.assertEqual(plan.cost, 80.0)
        self.assertFalse(plan.can_auto_move())
        self.assertEqual(plan.to_dict()["source"], "itinerary")


class TestTravelerAndActivity(unittest.TestCase):

    def test_traveler_interests(self):
        traveler = Traveler("Toli")
        traveler.add_interest("Food")
        traveler.add_interest("Food")
        self.assertEqual(traveler.interests, ["Food"])
        self.assertTrue(traveler.prefers_category("food"))

    def test_activity_checks(self):
        activity = Activity.from_row({"name": "Pasta", "destination": "Rome", "category": "Food",
                                      "cost": 65, "rating": 4.9})
        self.assertTrue(activity.is_within_budget(100))
        self.assertFalse(activity.is_within_budget(50))
        self.assertTrue(activity.meets_rating(4.5))
        self.assertTrue(activity.matches_interest(["food", "art"]))


class TestTripDatabaseRoundTrip(unittest.TestCase):

    def test_save_and_load(self):
        import database

        folder = tempfile.mkdtemp()
        try:
            with mock.patch.object(database, "DATABASE_FOLDER", folder), \
                 mock.patch.object(database, "DATABASE_PATH", os.path.join(folder, "t.db")):
                database.initialize_database()
                database.create_user("Toli", "t@example.com", "hash")
                user_id = database.get_user_by_email("t@example.com")["id"]

                database.create_trip(user_id, rome_trip().to_dict())
                row = database.get_user_trips(user_id)[0]
                database.create_itinerary_plan(row["id"], {
                    "name": "Colosseum", "plan_date": "2027-06-11", "cost": 80, "protected": 1,
                })

                loaded = Trip.from_row(row, database.get_itinerary_plans(row["id"]))

            self.assertEqual(loaded.trip_name, "Rome Summer Trip")
            self.assertEqual(loaded.interests, ["Food", "History"])
            self.assertEqual(loaded.max_daily_activities, 3)
            self.assertEqual(loaded.budget_reserve, 300)
            self.assertEqual(len(loaded.protected_plans()), 1)
            self.assertEqual(loaded.remaining_budget(), 3200 - 1830 - 80)
        finally:
            shutil.rmtree(folder, ignore_errors=True)
