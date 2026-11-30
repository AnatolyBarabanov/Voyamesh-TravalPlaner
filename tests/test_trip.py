import unittest

from services.change_service import (
    analyze_new_plan,
    times_overlap,
    analyze_plan_change,
    get_change_engine_rules,
)

from services.trip_service import (
    calculate_planning_progress,
    get_protected_count,
    get_trip_dates,
)


class TestTripService(unittest.TestCase):

    def setUp(self):
        self.trip = {
            "start_date": "2026-10-10",
            "end_date": "2026-10-12",
        }

    def test_trip_dates(self):
        dates = get_trip_dates(self.trip)

        self.assertEqual(len(dates), 3)
        self.assertEqual(dates[0].isoformat(), "2026-10-10")
        self.assertEqual(dates[1].isoformat(), "2026-10-11")
        self.assertEqual(dates[2].isoformat(), "2026-10-12")

    def test_planning_progress(self):
        reservations = [
            {
                "reservation_date": "2026-10-10",
            }
        ]

        plans = [
            {
                "plan_date": "2026-10-11",
            }
        ]

        progress = calculate_planning_progress(
            self.trip,
            reservations,
            plans,
        )

        self.assertEqual(progress["total_days"], 3)
        self.assertEqual(progress["planned_days"], 2)
        self.assertEqual(progress["open_days"], 1)

        self.assertEqual(
            progress["percentage"],
            67,
        )

    def test_duplicate_plans_same_day_count_once(self):
        reservations = []

        plans = [
            {
                "plan_date": "2026-10-10",
            },
            {
                "plan_date": "2026-10-10",
            },
        ]

        progress = calculate_planning_progress(
            self.trip,
            reservations,
            plans,
        )

        self.assertEqual(progress["planned_days"], 1)
        self.assertEqual(progress["open_days"], 2)

    def test_protected_count(self):
        reservations = [
            {
                "protected": True,
            },
            {
                "protected": False,
            },
        ]

        plans = [
            {
                "protected": True,
            },
            {
                "protected": True,
            },
            {
                "protected": False,
            },
        ]

        count = get_protected_count(
            reservations,
            plans,
        )

        self.assertEqual(count, 3)

    def test_times_overlap(self):
        self.assertTrue(
            times_overlap(
                "10:00",
                "12:00",
                "11:00",
                "13:00",
            )
        )

    def test_times_do_not_overlap(self):
        self.assertFalse(
            times_overlap(
                "10:00",
                "12:00",
                "12:00",
                "14:00",
            )
        )

    def test_missing_time_does_not_create_conflict(self):
        self.assertFalse(
            times_overlap(
                "",
                "",
                "12:00",
                "14:00",
            )
        )

    def test_new_plan_detects_conflict(self):
        existing_items = [
            {
                "name": "Museum",
                "start_time": "10:00",
                "end_time": "12:00",
                "protected": False,
            }
        ]

        result = analyze_new_plan(
            40,
            200,
            "11:00",
            "13:00",
            existing_items,
        )

        self.assertEqual(
            len(result["conflicts"]),
            1,
        )

        self.assertTrue(
            result["has_conflicts"]
        )

    def test_new_plan_detects_protected_conflict(self):
        existing_items = [
            {
                "name": "Dinner Reservation",
                "start_time": "18:00",
                "end_time": "20:00",
                "protected": True,
            }
        ]

        result = analyze_new_plan(
            50,
            300,
            "19:00",
            "21:00",
            existing_items,
        )

        self.assertEqual(
            len(result["protected_conflicts"]),
            1,
        )

        self.assertTrue(
            result["has_conflicts"]
        )

    def test_new_plan_budget_projection(self):
        result = analyze_new_plan(
            75,
            200,
            "14:00",
            "16:00",
            [],
        )

        self.assertEqual(
            result["projected_remaining"],
            125,
        )

    def test_new_plan_over_budget_warning(self):
        result = analyze_new_plan(
            150,
            100,
            "14:00",
            "16:00",
            [],
        )

        self.assertLess(
            result["projected_remaining"],
            0,
        )

        self.assertGreater(
            len(result["warnings"]),
            0,
        )

    def test_itinerary_rules_dsl_integration(self):
        items = [
            {
                "id": 2,
                "name": "Colosseum Tour",
                "plan_date": "2026-07-10",
                "start_time": "12:00",
                "end_time": "14:00",
                "protected": True,
                "source": "itinerary",
            },
            {
                "id": 3,
                "name": "Lunch",
                "plan_date": "2026-07-10",
                "start_time": "14:30",
                "end_time": "15:30",
                "protected": False,
                "source": "itinerary",
            },
        ]

        rules = get_change_engine_rules(
            items
        )

        self.assertTrue(
            rules["no_overlap"]
        )

        self.assertIn(
            "Colosseum Tour",
            rules["protected_plans"],
        )

        self.assertNotIn(
            "Lunch",
            rules["protected_plans"],
        )

    def test_change_engine_uses_dsl_protection(self):
        original = {
            "id": 1,
            "name": "Museum",
            "plan_date": "2026-07-10",
            "start_time": "10:00",
            "end_time": "11:00",
            "cost": 20,
            "protected": False,
        }

        proposed = {
            "id": 1,
            "name": "Museum",
            "plan_date": "2026-07-10",
            "start_time": "12:30",
            "end_time": "13:30",
            "cost": 20,
            "protected": False,
        }

        other_items = [
            {
                "id": 2,
                "name": "Colosseum Tour",
                "plan_date": "2026-07-10",
                "start_time": "12:00",
                "end_time": "14:00",
                "cost": 30,
                "protected": True,
                "source": "itinerary",
            }
        ]

        result = analyze_plan_change(
            original,
            proposed,
            other_items,
            500,
        )

        self.assertTrue(
            result["itinerary_rules"][
                "no_overlap"
            ]
        )

        self.assertTrue(
            result["has_conflicts"]
        )

        self.assertTrue(
            result["has_protected_conflicts"]
        )

        self.assertEqual(
            len(
                result[
                    "protected_conflicts"
                ]
            ),
            1,
        )

    def test_dsl_can_add_protection_rule(self):
        original = {
            "id": 1,
            "name": "Museum",
            "plan_date": "2026-07-10",
            "start_time": "10:00",
            "end_time": "11:00",
            "cost": 20,
            "protected": False,
        }

        proposed = {
            "id": 1,
            "name": "Museum",
            "plan_date": "2026-07-10",
            "start_time": "12:30",
            "end_time": "13:30",
            "cost": 20,
            "protected": False,
        }

        other_items = [
            {
                "id": 2,
                "name": "Lunch",
                "plan_date": "2026-07-10",
                "start_time": "12:00",
                "end_time": "14:00",
                "cost": 25,
                "protected": False,
                "source": "itinerary",
            }
        ]

        custom_rules = {
            "no_overlap": True,
            "protected_plans": [
                "Lunch"
            ],
        }

        result = analyze_plan_change(
            original,
            proposed,
            other_items,
            500,
            custom_rules=custom_rules,
        )

        self.assertTrue(
            result[
                "has_protected_conflicts"
            ]
        )

        self.assertIn(
            "Lunch",
            result[
                "itinerary_rules"
            ][
                "protected_plans"
            ],
        )

    def test_dsl_max_daily_activities_rule(self):
        original = {
            "id": 1,
            "name": "Museum",
            "plan_date": "2026-07-10",
            "start_time": "09:00",
            "end_time": "10:00",
            "cost": 20,
            "protected": False,
        }

        proposed = dict(original)

        others = [
            {
                "id": 2,
                "name": "Breakfast",
                "plan_date": "2026-07-10",
                "start_time": "10:30",
                "end_time": "11:30",
                "protected": False,
                "source": "itinerary",
            },
            {
                "id": 3,
                "name": "Tour",
                "plan_date": "2026-07-10",
                "start_time": "12:00",
                "end_time": "13:00",
                "protected": False,
                "source": "itinerary",
            },
        ]

        result = analyze_plan_change(
            original,
            proposed,
            others,
            500,
            custom_rules={
                "max_daily_activities": 2,
            },
        )

        warning = result[
            "rule_checks"
        ][
            "max_daily_activities"
        ]

        self.assertIsNotNone(
            warning
        )

        self.assertIn(
            "3 scheduled items",
            warning,
        )

    def test_dsl_keep_free_time_rule(self):
        original = {
            "id": 1,
            "name": "Museum",
            "plan_date": "2026-07-10",
            "start_time": "09:00",
            "end_time": "10:00",
            "cost": 20,
            "protected": False,
        }

        proposed = dict(original)

        others = [
            {
                "id": 2,
                "name": "Breakfast",
                "plan_date": "2026-07-10",
                "start_time": "10:30",
                "end_time": "11:30",
                "protected": False,
                "source": "itinerary",
            },
            {
                "id": 3,
                "name": "Tour",
                "plan_date": "2026-07-10",
                "start_time": "12:00",
                "end_time": "13:00",
                "protected": False,
                "source": "itinerary",
            },
        ]

        result = analyze_plan_change(
            original,
            proposed,
            others,
            500,
            custom_rules={
                "keep_free_time_hours": 2,
            },
        )

        warning = result[
            "rule_checks"
        ][
            "keep_free_time"
        ]

        self.assertIsNotNone(
            warning
        )

        self.assertIn(
            "1.0 hours",
            warning,
        )

    def test_dsl_budget_limit_rule(self):
        original = {
            "id": 1,
            "name": "Museum",
            "plan_date": "2026-07-10",
            "start_time": "09:00",
            "end_time": "10:00",
            "cost": 20,
            "protected": False,
        }

        proposed = dict(
            original
        )

        proposed[
            "cost"
        ] = 120

        result = analyze_plan_change(
            original,
            proposed,
            [],
            500,
            custom_rules={
                "budget_limit": 450,
            },
        )

        warning = result[
            "rule_checks"
        ][
            "budget_limit"
        ]

        self.assertIsNotNone(
            warning
        )

        self.assertEqual(
            result[
                "projected_remaining"
            ],
            400,
        )

        self.assertIn(
            "$450.00",
            warning,
        )


if __name__ == "__main__":
    unittest.main()