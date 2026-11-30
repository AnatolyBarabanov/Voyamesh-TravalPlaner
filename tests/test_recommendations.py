import unittest

from services.recommendation_service import (
    calculate_python_score,
    find_racket,
    rank_recommendations,
    rank_with_python,
    rank_with_racket,
)


RACKET_MISSING = (
    "Racket is not installed or not found (install Racket 8+ from racket-lang.org); "
    "the app falls back to the Python ranking."
)


class TestRecommendations(unittest.TestCase):

    def setUp(self):
        self.activities = [
            {
                "id": 1,
                "destination":
                    "Philadelphia",

                "name":
                    "Art Museum",

                "category":
                    "Art",

                "description":
                    "Museum visit",

                "cost":
                    25,

                "rating":
                    4.8,

                "duration_hours":
                    2,

                "location":
                    "Philadelphia",

                "indoor":
                    True,

                "featured":
                    True,
            },
            {
                "id": 2,
                "destination":
                    "Philadelphia",

                "name":
                    "City Walk",

                "category":
                    "History",

                "description":
                    "Walking tour",

                "cost":
                    15,

                "rating":
                    4.5,

                "duration_hours":
                    2,

                "location":
                    "Philadelphia",

                "indoor":
                    False,

                "featured":
                    False,
            },
        ]

        self.preferences = {
            "interests": [
                "Art"
            ],

            "max_activity_cost":
                50,

            "min_rating":
                4.0,

            "remaining_budget":
                100,
        }

    def test_python_interest_score(self):
        result = calculate_python_score(
            self.activities[0],
            self.preferences,
        )

        self.assertEqual(
            result["score"],
            11,
        )

        self.assertIn(
            "Matches one of your interests.",
            result["reasons"],
        )

    def test_python_ranking(self):
        ranked = rank_with_python(
            self.activities,
            self.preferences,
        )

        self.assertEqual(
            ranked[0][
                "name"
            ],
            "Art Museum",
        )

        self.assertEqual(
            ranked[1][
                "name"
            ],
            "City Walk",
        )

    def test_python_why_this_fits(self):
        ranked = rank_with_python(
            self.activities,
            self.preferences,
        )

        reasons = ranked[0][
            "why_this_fits"
        ]

        self.assertIn(
            "Matches one of your interests.",
            reasons,
        )

        self.assertIn(
            "Meets your preferred rating.",
            reasons,
        )

    @unittest.skipUnless(find_racket(), RACKET_MISSING)
    def test_racket_installation_found(self):
        racket = find_racket()

        self.assertIsNotNone(
            racket,
            "Racket executable was not found.",
        )

    @unittest.skipUnless(find_racket(), RACKET_MISSING)
    def test_real_racket_ranking(self):
        ranked = rank_with_racket(
            self.activities,
            self.preferences,
        )

        self.assertIsNotNone(
            ranked,
            "Racket recommendation engine failed.",
        )

        self.assertEqual(
            len(ranked),
            2,
        )

        self.assertEqual(
            ranked[0][
                "name"
            ],
            "Art Museum",
        )

        self.assertEqual(
            ranked[1][
                "name"
            ],
            "City Walk",
        )

    @unittest.skipUnless(find_racket(), RACKET_MISSING)
    def test_real_racket_interest_reason(self):
        ranked = rank_with_racket(
            self.activities,
            self.preferences,
        )

        self.assertIsNotNone(
            ranked
        )

        reasons = ranked[0][
            "why_this_fits"
        ]

        self.assertIn(
            "Matches one of your interests",
            reasons,
        )

    @unittest.skipUnless(find_racket(), RACKET_MISSING)
    def test_racket_does_not_expose_score(self):
        ranked = rank_with_racket(
            self.activities,
            self.preferences,
        )

        self.assertIsNotNone(
            ranked
        )

        self.assertNotIn(
            "_recommendation_score",
            ranked[0],
        )

        self.assertNotIn(
            "score",
            ranked[0],
        )

    def test_main_recommendation_function(self):
        ranked = rank_recommendations(
            self.activities,
            self.preferences,
        )

        self.assertEqual(
            ranked[0][
                "name"
            ],
            "Art Museum",
        )

        self.assertIn(
            "why_this_fits",
            ranked[0],
        )


if __name__ == "__main__":
    unittest.main()