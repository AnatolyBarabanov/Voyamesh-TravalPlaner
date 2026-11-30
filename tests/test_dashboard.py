"""Tests for the Dashboard widgets (services/dashboard_service.py)."""

import unittest
from datetime import date, datetime

from services import dashboard_service as ds


def trip(**overrides):
    row = {
        "id": 1, "trip_name": "Rome Getaway", "destination": "Rome, Italy",
        "start_date": "2027-06-10", "end_date": "2027-06-12",
        "total_budget": 3000, "flight_cost": 800, "accommodation_cost": 900,
        "other_fixed_costs": 0, "flight_booked": 1, "accommodation_booked": 1,
        "budget_reserve": 200, "travelers": 2,
    }
    row.update(overrides)
    return row


def plan(name, day, start="10:00", end="11:00", cost=0, protected=0, kind="Activity"):
    return {"name": name, "plan_date": day, "start_time": start, "end_time": end,
            "cost": cost, "protected": protected, "plan_type": kind}


def reservation(name, day, start="", kind="Flight", cost=0):
    return {"name": name, "reservation_date": day, "start_time": start, "end_time": "",
            "cost": cost, "protected": 1, "reservation_type": kind}


class CountdownTests(unittest.TestCase):

    def test_upcoming(self):
        result = ds.trip_countdown(trip(), today=date(2027, 5, 29))
        self.assertEqual((result["phase"], result["days"]), ("upcoming", 12))
        self.assertEqual(result["label"], "In 12 days")

    def test_tomorrow(self):
        self.assertEqual(ds.trip_countdown(trip(), today=date(2027, 6, 9))["label"], "Tomorrow")

    def test_in_progress(self):
        result = ds.trip_countdown(trip(), today=date(2027, 6, 11))
        self.assertEqual(result["phase"], "in_progress")
        self.assertEqual(result["label"], "Day 2 of 3")

    def test_past_and_bad_dates(self):
        self.assertEqual(ds.trip_countdown(trip(), today=date(2027, 6, 20))["phase"], "past")
        self.assertEqual(ds.trip_countdown(trip(end_date="2027-06-01"))["phase"], "unknown")


class ComingUpTests(unittest.TestCase):

    def setUp(self):
        self.events = ds.collect_events(
            trip(),
            [reservation("Flight to Rome", "2027-06-10", "10:30")],
            [plan("Colosseum Tour", "2027-06-11", "09:00", protected=1),
             plan("Dinner", "2027-06-10", "19:00"),
             plan("No date", None)],
        )

    def test_sorted_soonest_first_and_undated_dropped(self):
        upcoming = ds.upcoming_events(self.events, now=datetime(2027, 6, 1, 8, 0))
        self.assertEqual([e["name"] for e in upcoming], ["Flight to Rome", "Dinner", "Colosseum Tour"])

    def test_past_events_today_are_dropped(self):
        upcoming = ds.upcoming_events(self.events, now=datetime(2027, 6, 10, 12, 0))
        self.assertEqual(upcoming[0]["name"], "Dinner")

    def test_limit(self):
        self.assertEqual(len(ds.upcoming_events(self.events, now=datetime(2027, 1, 1), limit=2)), 2)

    def test_when_labels(self):
        event = self.events[0]
        self.assertEqual(ds.event_when(event, today=date(2027, 6, 10)), "Today · 10:30 AM")
        self.assertEqual(ds.event_when(event, today=date(2027, 6, 9)), "Tomorrow · 10:30 AM")
        self.assertEqual(ds.event_when(event, today=date(2027, 6, 1)), "Thu, Jun 10 · 10:30 AM")


class ChecklistTests(unittest.TestCase):

    def test_complete_trip_is_all_set(self):
        plans = [plan("A", "2027-06-10"), plan("B", "2027-06-11"), plan("C", "2027-06-12")]
        items = ds.planning_checklist(trip(), [], plans)
        self.assertTrue(all(item["done"] for item in items), items)
        self.assertEqual(ds.checklist_summary(items), "All set")

    def test_open_items_have_next_steps(self):
        plans = [plan("A", "2027-06-10", "10:00", "12:00"), plan("B", "2027-06-10", "11:00", "13:00")]
        items = {i["key"]: i for i in ds.planning_checklist(
            trip(accommodation_booked=0, flight_booked=0), [], plans)}
        self.assertFalse(items["hotel"]["done"])
        self.assertFalse(items["flight"]["done"])
        self.assertFalse(items["days"]["done"])
        self.assertIn("Plan Day 2", items["days"]["hint"])
        self.assertFalse(items["overlaps"]["done"])
        self.assertIn("1 overlap", items["overlaps"]["hint"])

    def test_flight_found_in_reservations(self):
        items = {i["key"]: i for i in ds.planning_checklist(
            trip(flight_booked=0), [reservation("Flight to Rome", "2027-06-10")], [])}
        self.assertTrue(items["flight"]["done"])

    def test_reserve_spent(self):
        # 3000 budget - 1700 fixed - 1200 plans = 100 left, reserve 200
        items = {i["key"]: i for i in ds.planning_checklist(
            trip(), [], [plan("Big", "2027-06-10", cost=1200)])}
        self.assertFalse(items["reserve"]["done"])
        self.assertIn("$100.00 into the reserve", items["reserve"]["hint"])

    def test_summary_text(self):
        items = [{"label": "Hotel added", "done": False}, {"label": "Budget set", "done": True},
                 {"label": "Every day has a plan", "done": False}]
        self.assertEqual(ds.checklist_summary(items), "2 things left: hotel added, every day has a plan")


class RecentActivityTests(unittest.TestCase):

    def test_only_newest_active_change_per_trip_is_undoable(self):
        rows = [
            {"id": 9, "trip_id": 1, "undone": 1},
            {"id": 8, "trip_id": 1, "undone": 0},
            {"id": 7, "trip_id": 2, "undone": 0},
            {"id": 6, "trip_id": 1, "undone": 0},
        ]
        self.assertEqual(ds.newest_active_ids(rows), {8, 7})

    def test_time_ago(self):
        now = datetime(2026, 11, 27, 12, 0, 0)
        self.assertEqual(ds.time_ago("2026-11-27 11:59:40", now), "just now")
        self.assertEqual(ds.time_ago("2026-11-27 11:30:00", now), "30 min ago")
        self.assertEqual(ds.time_ago("2026-11-26 10:00:00", now), "yesterday")
        self.assertEqual(ds.time_ago("2026-11-20 10:00:00", now), "Nov 20")
        self.assertEqual(ds.time_ago("not a date", now), "")

    def test_describe_change(self):
        self.assertEqual(ds.describe_change({"summary": "Moved Dinner to Saturday"}), "Moved Dinner to Saturday")
        self.assertEqual(ds.describe_change({"summary": "", "action_type": "move"}), "Moved a plan")


if __name__ == "__main__":
    unittest.main()
