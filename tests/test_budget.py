import unittest

from services.budget_service import (
    calculate_budget,
    calculate_fixed_costs,
    calculate_plan_costs,
    calculate_projected_budget,
    calculate_reservation_costs,
)


class TestBudgetService(unittest.TestCase):

    def setUp(self):
        self.trip = {
            "total_budget": 3000,
            "flight_cost": 500,
            "accommodation_cost": 800,
            "other_fixed_costs": 100,
        }

        self.reservations = [
            {
                "name": "Dinner Reservation",
                "cost": 120,
            },
            {
                "name": "Airport Transfer",
                "cost": 60,
            },
        ]

        self.plans = [
            {
                "name": "Museum",
                "cost": 30,
            },
            {
                "name": "Walking Tour",
                "cost": 50,
            },
        ]

    def test_fixed_costs(self):
        result = calculate_fixed_costs(
            self.trip
        )

        self.assertEqual(
            result["flight_cost"],
            500,
        )

        self.assertEqual(
            result["accommodation_cost"],
            800,
        )

        self.assertEqual(
            result["other_fixed_costs"],
            100,
        )

        self.assertEqual(
            result["fixed_costs"],
            1400,
        )

    def test_reservation_costs(self):
        result = (
            calculate_reservation_costs(
                self.reservations
            )
        )

        self.assertEqual(
            result,
            180,
        )

    def test_plan_costs(self):
        result = calculate_plan_costs(
            self.plans
        )

        self.assertEqual(
            result,
            80,
        )

    def test_complete_budget(self):
        result = calculate_budget(
            self.trip,
            self.reservations,
            self.plans,
        )

        # 500 + 800 + 100 = 1400 fixed
        # 120 + 60 = 180 reservations
        # 30 + 50 = 80 itinerary
        # Total = 1660

        self.assertEqual(
            result["fixed_costs"],
            1400,
        )

        self.assertEqual(
            result["reservation_costs"],
            180,
        )

        self.assertEqual(
            result["plan_costs"],
            80,
        )

        self.assertEqual(
            result["planned_total"],
            1660,
        )

        self.assertEqual(
            result["remaining"],
            1340,
        )

        self.assertFalse(
            result["over_budget"]
        )

    def test_over_budget(self):
        trip = {
            "total_budget": 1000,
            "flight_cost": 600,
            "accommodation_cost": 500,
            "other_fixed_costs": 100,
        }

        result = calculate_budget(
            trip,
            [],
            [],
        )

        self.assertEqual(
            result["planned_total"],
            1200,
        )

        self.assertEqual(
            result["remaining"],
            -200,
        )

        self.assertTrue(
            result["over_budget"]
        )

        self.assertEqual(
            result["over_budget_amount"],
            200,
        )

    def test_projected_budget_after_change(self):
        current_budget = {
            "remaining": 500,
        }

        result = calculate_projected_budget(
            current_budget=current_budget,
            old_cost=50,
            new_cost=80,
        )

        self.assertEqual(
            result["cost_difference"],
            30,
        )

        self.assertEqual(
            result["projected_remaining"],
            470,
        )

        self.assertFalse(
            result["over_budget"]
        )

    def test_projected_budget_goes_over(self):
        current_budget = {
            "remaining": 20,
        }

        result = calculate_projected_budget(
            current_budget=current_budget,
            old_cost=10,
            new_cost=50,
        )

        self.assertEqual(
            result["cost_difference"],
            40,
        )

        self.assertEqual(
            result["projected_remaining"],
            -20,
        )

        self.assertTrue(
            result["over_budget"]
        )

        self.assertEqual(
            result["over_budget_amount"],
            20,
        )

if __name__ == "__main__":
    unittest.main()