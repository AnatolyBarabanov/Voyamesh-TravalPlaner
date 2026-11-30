"""
Tests for the activity catalog (catalog/activities.csv) and how it is
loaded into SQLite.
"""

import os
import shutil
import tempfile
import unittest
from collections import Counter
from unittest import mock

import database

ALLOWED_CATEGORIES = {
    "Food", "History", "Museums", "Nature", "Shopping", "Nightlife",
    "Art", "Architecture", "Adventure", "Relaxation", "Family",
    "Local Culture", "Sightseeing",
}


class TestCatalogFile(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.rows = database.load_activity_catalog()

    def test_catalog_is_large(self):
        destinations = {row[0] for row in self.rows}
        countries = {row[0].rsplit(",", 1)[-1].strip() for row in self.rows}
        self.assertGreaterEqual(len(self.rows), 500)
        self.assertGreaterEqual(len(destinations), 60)
        self.assertGreaterEqual(len(countries), 40)

    def test_every_destination_has_enough_activities(self):
        counts = Counter(row[0] for row in self.rows)
        for destination, count in counts.items():
            self.assertGreaterEqual(count, 16, destination)

    def test_free_and_rainy_day_tags_match_the_data(self):
        for row in self.rows:
            tags = row[11].split(";")
            self.assertEqual("Free" in tags, row[4] == 0, row[1])
            self.assertEqual("Rainy day" in tags, row[8] == 1, row[1])

    def test_destination_format_is_city_comma_country(self):
        for row in self.rows:
            self.assertIn(",", row[0], row[0])

    def test_categories_match_the_app(self):
        for row in self.rows:
            self.assertIn(row[2], ALLOWED_CATEGORIES, row[:3])

    def test_values_are_valid(self):
        for (destination, name, category, description, cost, rating,
             hours, location, indoor, featured, best_time, tags) in self.rows:
            self.assertTrue(name and description and location, name)
            self.assertIn(best_time, database.TIMES_OF_DAY + ["Any time"], name)
            for tag in filter(None, tags.split(";")):
                self.assertIn(tag, database.ACTIVITY_TAGS, name)
            self.assertGreaterEqual(cost, 0, name)
            self.assertTrue(0 <= rating <= 5, name)
            self.assertGreater(hours, 0, name)
            self.assertIn(indoor, (0, 1), name)
            self.assertIn(featured, (0, 1), name)

    def test_no_duplicate_activities(self):
        keys = Counter((row[0], row[1]) for row in self.rows)
        duplicates = [key for key, count in keys.items() if count > 1]
        self.assertEqual(duplicates, [])

    def test_dashboard_destinations_all_have_activities(self):
        from services.explore_regions import EXPLORE_REGIONS
        destinations = {row[0] for row in self.rows}
        for region, places in EXPLORE_REGIONS.items():
            for place in places:
                self.assertIn(place, destinations, f"{region}: {place}")

    def test_missing_file_returns_empty_list(self):
        self.assertEqual(database.load_activity_catalog("/no/such/file.csv"), [])


class TestCatalogInDatabase(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.patch = mock.patch.object(
            database, "DATABASE_PATH", os.path.join(self.folder, "test.db")
        )
        self.patch.start()
        database.initialize_database()

    def tearDown(self):
        self.patch.stop()
        shutil.rmtree(self.folder, ignore_errors=True)

    def test_destinations_are_loaded(self):
        destinations = database.get_destinations()
        self.assertIn("Kyoto, Japan", destinations)
        self.assertIn("Cape Town, South Africa", destinations)
        self.assertEqual(destinations, sorted(destinations))

    def test_search_works_for_a_new_city(self):
        results = database.search_activities("Lisbon", "All", "All", False, "All")
        names = {row["name"] for row in results}
        self.assertIn("Tram 28 Ride", names)

    def test_search_filters_still_apply(self):
        results = database.search_activities("Bangkok, Thailand", "Food", 50, False, "All")
        self.assertTrue(results)
        for row in results:
            self.assertEqual(row["category"], "Food")
            self.assertLessEqual(row["cost"], 50)

    def test_price_level_is_computed_by_sql(self):
        rows = database.search_activities("Paris, France")
        levels = {row["name"]: row["price_level"] for row in rows}
        for row in rows:
            cost = row["cost"]
            expected = "Free" if cost == 0 else "$" if cost < 25 else "$$" if cost < 75 else "$$$"
            self.assertEqual(levels[row["name"]], expected, row["name"])

    def test_outdoor_setting_filter(self):
        rows = database.search_activities("Rome, Italy", setting="Outdoor")
        self.assertTrue(rows)
        self.assertTrue(all(row["indoor"] == 0 for row in rows))

    def test_time_of_day_includes_any_time(self):
        rows = database.search_activities("Tokyo, Japan", time_of_day="Evening")
        self.assertTrue(rows)
        self.assertTrue(all(row["best_time"] in ("Evening", "Any time") for row in rows))

    def test_tags_must_all_match(self):
        rows = database.search_activities("London", tags=["Free", "Family friendly"])
        self.assertTrue(rows)
        for row in rows:
            tags = row["tags"].split(";")
            self.assertIn("Free", tags)
            self.assertIn("Family friendly", tags)

    def test_price_range_and_duration(self):
        rows = database.search_activities("Barcelona", min_cost=10, max_cost=40, max_duration=2)
        self.assertTrue(rows)
        for row in rows:
            self.assertTrue(10 <= row["cost"] <= 40, row["name"])
            self.assertLessEqual(row["duration_hours"], 2, row["name"])

    def test_sort_by_price(self):
        rows = database.search_activities("Kyoto, Japan", sort="price_low")
        costs = [row["cost"] for row in rows]
        self.assertEqual(costs, sorted(costs))

    def test_trip_search_passes_filters_through(self):
        rows, _ = database.search_trip_activities("Japan", setting="Indoor")
        self.assertTrue(rows)
        self.assertTrue(all(row["indoor"] == 1 for row in rows))

    def test_old_database_gets_the_new_columns(self):
        old_path = os.path.join(self.folder, "old.db")
        import sqlite3
        connection = sqlite3.connect(old_path)
        connection.execute(
            "CREATE TABLE activities (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "destination TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL, "
            "description TEXT, cost REAL DEFAULT 0, rating REAL DEFAULT 0, "
            "duration_hours REAL DEFAULT 1, location TEXT, indoor INTEGER DEFAULT 0, "
            "featured INTEGER DEFAULT 0, UNIQUE(destination, name))"
        )
        connection.execute(
            "INSERT INTO activities (destination, name, category) "
            "VALUES ('Rome, Italy', 'Colosseum Guided Tour', 'History')"
        )
        connection.commit()
        connection.close()
        with mock.patch.object(database, "DATABASE_PATH", old_path):
            database.initialize_database()
            row = database.search_activities("Rome", tags=["Iconic"])[0]
            with database.get_connection() as check:
                kept = check.execute(
                    "SELECT id, description FROM activities WHERE name = 'Colosseum Guided Tour'"
                ).fetchone()
        self.assertIn("Iconic", row["tags"])
        self.assertEqual(kept["id"], 1)
        self.assertTrue(kept["description"])

    def test_seeding_twice_adds_no_duplicates(self):
        def count():
            with database.get_connection() as connection:
                return connection.execute("SELECT COUNT(*) FROM activities").fetchone()[0]

        before = count()
        database.seed_activities()
        self.assertEqual(count(), before)


if __name__ == "__main__":
    unittest.main()


class TestResolveDestination(unittest.TestCase):

    DESTINATIONS = [
        "Kyoto, Japan", "Osaka, Japan", "Tokyo, Japan", "New York, USA",
        "Philadelphia, USA", "London, United Kingdom", "Paris, France",
        "Washington, D.C., USA",
    ]

    def resolve(self, text):
        return database.resolve_destination(text, self.DESTINATIONS)

    def test_exact_destination_and_city(self):
        self.assertEqual(self.resolve("Tokyo, Japan")["matches"], ["Tokyo, Japan"])
        self.assertEqual(self.resolve("tokyo")["matches"], ["Tokyo, Japan"])

    def test_country_gives_all_its_cities(self):
        result = self.resolve("Japan")
        self.assertEqual(result["kind"], "country")
        self.assertEqual(len(result["matches"]), 3)

    def test_country_aliases(self):
        self.assertEqual(self.resolve("UK")["matches"], ["London, United Kingdom"])
        self.assertEqual(len(self.resolve("United States")["matches"]), 3)

    def test_longer_and_shorter_names(self):
        self.assertEqual(self.resolve("New York City")["matches"], ["New York, USA"])
        self.assertEqual(self.resolve("Washington")["matches"], ["Washington, D.C., USA"])

    def test_city_with_wrong_country_is_not_a_match(self):
        self.assertEqual(self.resolve("Paris, Texas")["kind"], "none")

    def test_uncovered_city_suggests_same_country(self):
        result = self.resolve("Nagano, Japan")
        self.assertEqual(result["kind"], "none")
        self.assertEqual(len(result["same_country"]), 3)

    def test_typo_gets_did_you_mean(self):
        result = self.resolve("Tokio")
        self.assertEqual(result["kind"], "none")
        self.assertEqual(result["did_you_mean"], ["Tokyo, Japan"])

    def test_unknown_place(self):
        result = self.resolve("Oslo, Norway")
        self.assertEqual((result["kind"], result["matches"], result["same_country"]), ("none", [], []))
        self.assertEqual(self.resolve("")["kind"], "none")


class TestTripSearchAndDestinationChange(unittest.TestCase):

    setUp = TestCatalogInDatabase.setUp
    tearDown = TestCatalogInDatabase.tearDown

    def test_country_trip_finds_several_cities(self):
        activities, resolution = database.search_trip_activities("Japan")
        self.assertEqual(resolution["kind"], "country")
        self.assertEqual(
            {row["destination"] for row in activities},
            {"Tokyo, Japan", "Kyoto, Japan", "Osaka, Japan"},
        )

    def test_uncovered_trip_finds_nothing(self):
        activities, resolution = database.search_trip_activities("Oslo, Norway")
        self.assertEqual((activities, resolution["kind"]), ([], "none"))

    def test_destination_change_needs_the_owner(self):
        import auth
        auth.register_user("Owner", "owner@example.com", "password123")
        owner = auth.login_user("owner@example.com", "password123")
        trip_id = database.create_trip(owner["id"], dict(
            trip_name="Typo Trip", destination="Tokio", start_date="2027-04-01",
            end_date="2027-04-05", travelers=1, total_budget=2000,
        ))
        self.assertFalse(database.update_trip_destination(trip_id, owner["id"] + 99, "Tokyo, Japan"))
        self.assertFalse(database.update_trip_destination(trip_id, owner["id"], "  "))
        self.assertTrue(database.update_trip_destination(trip_id, owner["id"], "Tokyo, Japan"))
        self.assertEqual(database.get_trip(trip_id)["destination"], "Tokyo, Japan")
