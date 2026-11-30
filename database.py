import difflib
import csv
import json
import os
import sqlite3
from contextlib import closing


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DATABASE_FOLDER = "data"
DATABASE_PATH = os.path.join(
    DATABASE_FOLDER,
    "voyamesh.db",
)


# ============================================================
# CONNECTION
# ============================================================

def get_connection():
    os.makedirs(
        DATABASE_FOLDER,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    connection.row_factory = (
        sqlite3.Row
    )

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    # ========================================================
    # USERS
    # ========================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            email TEXT NOT NULL UNIQUE,

            password_hash TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # ========================================================
    # TRIPS
    # ========================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            
            prevent_overlaps INTEGER DEFAULT 1,
            max_daily_activities INTEGER DEFAULT 4,
            keep_free_time_hours REAL DEFAULT 1.0,
            budget_reserve REAL DEFAULT 0,

            user_id INTEGER NOT NULL,

            trip_name TEXT NOT NULL,
            destination TEXT NOT NULL,

            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,

            travelers INTEGER DEFAULT 1,

            total_budget REAL DEFAULT 0,

            flight_cost REAL DEFAULT 0,
            accommodation_cost REAL DEFAULT 0,
            other_fixed_costs REAL DEFAULT 0,

            flight_booked INTEGER DEFAULT 0,
            accommodation_booked INTEGER DEFAULT 0,

            spending_style TEXT,

            interests TEXT,

            travel_pace TEXT,

            max_activity_cost REAL DEFAULT 0,
            min_rating REAL DEFAULT 0,

            priorities TEXT,
            must_do TEXT,

            additional_notes TEXT,

            status TEXT DEFAULT 'Planning',

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
        )
        """
    )

    # ========================================================
    # RESERVATIONS
    # ========================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            trip_id INTEGER NOT NULL,

            reservation_type TEXT,

            name TEXT NOT NULL,

            reservation_date TEXT,

            start_time TEXT,
            end_time TEXT,

            cost REAL DEFAULT 0,

            protected INTEGER DEFAULT 0,

            protection_reason TEXT,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (trip_id)
                REFERENCES trips(id)
                ON DELETE CASCADE
        )
        """
    )

    # ========================================================
    # ITINERARY PLANS
    # ========================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS itinerary_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            trip_id INTEGER NOT NULL,

            plan_type TEXT,

            name TEXT NOT NULL,

            plan_date TEXT,

            start_time TEXT,
            end_time TEXT,

            cost REAL DEFAULT 0,

            location TEXT,

            notes TEXT,

            protected INTEGER DEFAULT 0,

            protection_reason TEXT,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (trip_id)
                REFERENCES trips(id)
                ON DELETE CASCADE
        )
        """
    )

    # ========================================================
    # ACTIVITIES
    # ========================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            destination TEXT NOT NULL,

            name TEXT NOT NULL,

            category TEXT NOT NULL,

            description TEXT,

            cost REAL DEFAULT 0,

            rating REAL DEFAULT 0,

            duration_hours REAL DEFAULT 1,

            location TEXT,

            indoor INTEGER DEFAULT 0,

            featured INTEGER DEFAULT 0,

            best_time TEXT DEFAULT 'Any time',

            tags TEXT DEFAULT '',

            UNIQUE(
                destination,
                name
            )
        )
        """
    )

    # ========================================================
    # CHANGE HISTORY
    # ========================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS change_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            trip_id INTEGER NOT NULL,

            action_type TEXT NOT NULL,

            summary TEXT NOT NULL,

            before_data TEXT NOT NULL,
            after_data TEXT NOT NULL,

            undone INTEGER DEFAULT 0,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            undone_at TIMESTAMP,

            FOREIGN KEY (trip_id)
                REFERENCES trips(id)
                ON DELETE CASCADE
        )
        """
    )

    ensure_trip_rule_columns()
    ensure_activity_columns()
    connection.commit()
    connection.close()

    ensure_ai_tables()

    # Seed after the tables exist.
    seed_activities()


# ============================================================
# USERS
# ============================================================

def create_user(
    name,
    email,
    password_hash,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO users (
            name,
            email,
            password_hash
        )
        VALUES (?, ?, ?)
        """,
        (
            name,
            email,
            password_hash,
        ),
    )

    user_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return user_id


def get_user_by_email(
    email,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM users
        WHERE LOWER(email) = LOWER(?)
        """,
        (
            email,
        ),
    )

    user = cursor.fetchone()

    connection.close()

    return user


# ============================================================
# TRIPS
# ============================================================

def create_trip(
    user_id,
    trip,
):
    connection = get_connection()
    cursor = connection.cursor()

    interests = json.dumps(
        trip.get(
            "interests",
            [],
        )
    )

    priorities = json.dumps(
        trip.get(
            "priorities",
            [],
        )
    )

    must_do = json.dumps(
        trip.get(
            "must_do",
            [],
        )
    )

    cursor.execute(
        """
        INSERT INTO trips (
            user_id,

            prevent_overlaps,
            max_daily_activities,
            keep_free_time_hours,
            budget_reserve,

            trip_name,
            destination,

            start_date,
            end_date,

            travelers,

            total_budget,

            flight_cost,
            accommodation_cost,
            other_fixed_costs,

            flight_booked,
            accommodation_booked,

            spending_style,

            interests,

            travel_pace,

            max_activity_cost,
            min_rating,

            priorities,
            must_do,

            additional_notes,

            status
        )
        VALUES (
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?
        )
        """,
        (
            user_id,

            int(
                bool(
                    trip.get(
                        "prevent_overlaps",
                        True,
                    )
                )
            ),

            int(
                trip.get(
                    "max_daily_activities",
                    4,
                )
                or 4
            ),

            float(
                trip.get(
                    "keep_free_time_hours",
                    1.0,
                )
                or 0
            ),

            float(
                trip.get(
                    "budget_reserve",
                    0,
                )
                or 0
            ),

            trip.get(
                "trip_name",
                "My Trip",
            ),

            trip.get(
                "destination",
                "",
            ),

            str(
                trip.get(
                    "start_date",
                    "",
                )
            ),

            str(
                trip.get(
                    "end_date",
                    "",
                )
            ),

            int(
                trip.get(
                    "travelers",
                    1,
                )
                or 1
            ),

            float(
                trip.get(
                    "total_budget",
                    0,
                )
                or 0
            ),

            float(
                trip.get(
                    "flight_cost",
                    0,
                )
                or 0
            ),

            float(
                trip.get(
                    "accommodation_cost",
                    0,
                )
                or 0
            ),

            float(
                trip.get(
                    "other_fixed_costs",
                    0,
                )
                or 0
            ),

            int(
                bool(
                    trip.get(
                        "flight_booked",
                        False,
                    )
                )
            ),

            int(
                bool(
                    trip.get(
                        "accommodation_booked",
                        False,
                    )
                )
            ),

            trip.get(
                "spending_style",
                "",
            ),

            interests,

            trip.get(
                "travel_pace",
                "",
            ),

            float(
                trip.get(
                    "max_activity_cost",
                    0,
                )
                or 0
            ),

            float(
                trip.get(
                    "min_rating",
                    0,
                )
                or 0
            ),

            priorities,

            must_do,

            trip.get(
                "additional_notes",
                "",
            ),

            trip.get(
                "status",
                "Planning",
            ),
        ),
    )

    trip_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return trip_id

def get_user_trips(
    user_id,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM trips

        WHERE user_id = ?

        ORDER BY
            start_date ASC,
            created_at DESC
        """,
        (
            user_id,
        ),
    )

    trips = cursor.fetchall()

    connection.close()

    return trips


def get_trip(
    trip_id,
    user_id=None,
):
    connection = get_connection()
    cursor = connection.cursor()

    if user_id is None:

        cursor.execute(
            """
            SELECT *
            FROM trips
            WHERE id = ?
            """,
            (
                trip_id,
            ),
        )

    else:

        cursor.execute(
            """
            SELECT *
            FROM trips

            WHERE id = ?
            AND user_id = ?
            """,
            (
                trip_id,
                user_id,
            ),
        )

    trip = cursor.fetchone()

    connection.close()

    return trip


# ============================================================
# RESERVATIONS
# ============================================================

def create_reservation(
    trip_id,
    reservation,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO reservations (
            trip_id,

            reservation_type,

            name,

            reservation_date,

            start_time,
            end_time,

            cost,

            protected,

            protection_reason
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            trip_id,

            reservation.get(
                "reservation_type",
                "Reservation",
            ),

            reservation.get(
                "name",
                "",
            ),

            str(
                reservation.get(
                    "reservation_date",
                    "",
                )
            ),

            reservation.get(
                "start_time",
                "",
            ),

            reservation.get(
                "end_time",
                "",
            ),

            float(
                reservation.get(
                    "cost",
                    0,
                )
                or 0
            ),

            int(
                bool(
                    reservation.get(
                        "protected",
                        False,
                    )
                )
            ),

            reservation.get(
                "protection_reason",
                "",
            ),
        ),
    )

    reservation_id = (
        cursor.lastrowid
    )

    connection.commit()
    connection.close()

    return reservation_id


def get_trip_reservations(
    trip_id,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM reservations

        WHERE trip_id = ?

        ORDER BY
            reservation_date ASC,
            start_time ASC,
            id ASC
        """,
        (
            trip_id,
        ),
    )

    reservations = cursor.fetchall()

    connection.close()

    return reservations


# ============================================================
# ITINERARY PLANS
# ============================================================

def create_itinerary_plan(
    trip_id,
    plan,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO itinerary_plans (
            trip_id,

            plan_type,

            name,

            plan_date,

            start_time,
            end_time,

            cost,

            location,
            notes,

            protected,

            protection_reason
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            trip_id,

            plan.get(
                "plan_type",
                "Activity",
            ),

            plan.get(
                "name",
                "",
            ),

            str(
                plan.get(
                    "plan_date",
                    "",
                )
            ),

            plan.get(
                "start_time",
                "",
            ),

            plan.get(
                "end_time",
                "",
            ),

            float(
                plan.get(
                    "cost",
                    0,
                )
                or 0
            ),

            plan.get(
                "location",
                "",
            ),

            plan.get(
                "notes",
                "",
            ),

            int(
                bool(
                    plan.get(
                        "protected",
                        False,
                    )
                )
            ),

            plan.get(
                "protection_reason",
                "",
            ),
        ),
    )

    plan_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return plan_id


def get_itinerary_plans(
    trip_id,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM itinerary_plans

        WHERE trip_id = ?

        ORDER BY
            plan_date ASC,
            start_time ASC,
            id ASC
        """,
        (
            trip_id,
        ),
    )

    plans = cursor.fetchall()

    connection.close()

    return plans


def get_itinerary_plans_for_date(
    trip_id,
    plan_date,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM itinerary_plans

        WHERE trip_id = ?
        AND plan_date = ?

        ORDER BY
            start_time ASC,
            id ASC
        """,
        (
            trip_id,
            str(plan_date),
        ),
    )

    plans = cursor.fetchall()

    connection.close()

    return plans


def get_itinerary_plan(
    plan_id,
    trip_id,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM itinerary_plans

        WHERE id = ?
        AND trip_id = ?
        """,
        (
            plan_id,
            trip_id,
        ),
    )

    plan = cursor.fetchone()

    connection.close()

    return plan


def update_itinerary_plan(
    plan_id,
    trip_id,
    plan,
):
    connection = get_connection()
    cursor = connection.cursor()

    _update_plan_with_cursor(
        cursor,
        plan_id,
        trip_id,
        plan,
    )

    connection.commit()
    connection.close()


def delete_itinerary_plan(
    plan_id,
    trip_id,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        DELETE FROM itinerary_plans

        WHERE id = ?
        AND trip_id = ?
        """,
        (
            plan_id,
            trip_id,
        ),
    )

    connection.commit()
    connection.close()


def set_itinerary_plan_protected(
    plan_id,
    trip_id,
    protected,
    protection_reason="",
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        UPDATE itinerary_plans

        SET
            protected = ?,
            protection_reason = ?

        WHERE id = ?
        AND trip_id = ?
        """,
        (
            int(
                bool(protected)
            ),

            protection_reason,

            plan_id,
            trip_id,
        ),
    )

    connection.commit()
    connection.close()


# ============================================================
# ACTIVITIES
# ============================================================

def get_activity_by_id(
    activity_id,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM activities
        WHERE id = ?
        """,
        (
            activity_id,
        ),
    )

    activity = cursor.fetchone()

    connection.close()

    return activity


# Tags an activity can carry (stored as "Tag;Tag" in activities.tags).
ACTIVITY_TAGS = [
    "Family friendly",
    "Free",
    "Book ahead",
    "Iconic",
    "Hidden gem",
    "Romantic",
    "Active",
    "Rainy day",
]

TIMES_OF_DAY = ["Morning", "Afternoon", "Evening"]

# ORDER BY clauses for the Explore "Sort by" choice.
SORT_ORDERS = {
    "featured": "featured DESC, rating DESC, cost ASC",
    "rating": "rating DESC, cost ASC",
    "price_low": "cost ASC, rating DESC",
    "price_high": "cost DESC, rating DESC",
    "duration": "duration_hours ASC, rating DESC",
}

# Price level, computed by SQL from the cost (declarative).
PRICE_LEVEL_SQL = """
    CASE
        WHEN cost = 0 THEN 'Free'
        WHEN cost < 25 THEN '$'
        WHEN cost < 75 THEN '$$'
        ELSE '$$$'
    END AS price_level
"""


def search_activities(
    destination,
    category=None,
    max_cost=None,
    indoor_only=False,
    min_rating=None,
    min_cost=None,
    max_duration=None,
    setting=None,
    time_of_day=None,
    tags=None,
    sort="featured",
):
    """
    Search activities using the interface expected
    by views/explore.py.

    'All' (or None) means no filter.
        setting      "Indoor" or "Outdoor"
        time_of_day  "Morning", "Afternoon" or "Evening"
                     (activities marked "Any time" always match)
        tags         list of tags; an activity must have all of them
        sort         a key of SORT_ORDERS
    """

    connection = get_connection()
    cursor = connection.cursor()

    clean_destination = (
        destination.strip()
        if destination
        else ""
    )

    destination_search = (
        "%"
        + clean_destination
        + "%"
    )

    query = """
        SELECT *,
    """ + PRICE_LEVEL_SQL + """
        FROM activities

        WHERE LOWER(destination)
        LIKE LOWER(?)
    """

    parameters = [
        destination_search
    ]

    # --------------------------------------------------------
    # CATEGORY
    # --------------------------------------------------------

    if (
        category
        and category != "All"
    ):

        query += """
            AND category = ?
        """

        parameters.append(
            category
        )

    # --------------------------------------------------------
    # MAX COST
    # --------------------------------------------------------

    if (
        max_cost is not None
        and max_cost != "All"
        and max_cost != ""
    ):

        try:

            numeric_max_cost = float(
                max_cost
            )

            query += """
                AND cost <= ?
            """

            parameters.append(
                numeric_max_cost
            )

        except (
            ValueError,
            TypeError,
        ):
            pass

    # --------------------------------------------------------
    # INDOOR
    # --------------------------------------------------------

    if indoor_only or setting == "Indoor":

        query += """
            AND indoor = 1
        """

    elif setting == "Outdoor":

        query += """
            AND indoor = 0
        """

    # --------------------------------------------------------
    # MIN COST AND MAX DURATION
    # --------------------------------------------------------

    for value, condition in (
        (min_cost, "AND cost >= ?"),
        (max_duration, "AND duration_hours <= ?"),
    ):
        if value is None or value in ("All", ""):
            continue
        try:
            parameters.append(float(value))
            query += "\n            " + condition
        except (ValueError, TypeError):
            pass

    # --------------------------------------------------------
    # TIME OF DAY
    # --------------------------------------------------------

    if time_of_day in TIMES_OF_DAY:

        query += """
            AND (best_time = ? OR best_time = 'Any time')
        """

        parameters.append(
            time_of_day
        )

    # --------------------------------------------------------
    # TAGS (every chosen tag must be present)
    # --------------------------------------------------------

    for tag in tags or []:

        query += """
            AND (';' || tags || ';') LIKE ?
        """

        parameters.append(
            f"%;{tag};%"
        )

    # --------------------------------------------------------
    # MINIMUM RATING
    # --------------------------------------------------------

    if (
        min_rating is not None
        and min_rating != "All"
        and min_rating != ""
    ):

        try:

            numeric_min_rating = float(
                min_rating
            )

            query += """
                AND rating >= ?
            """

            parameters.append(
                numeric_min_rating
            )

        except (
            ValueError,
            TypeError,
        ):
            pass

    # --------------------------------------------------------
    # SORT
    # --------------------------------------------------------

    query += """
        ORDER BY
    """ + SORT_ORDERS.get(sort, SORT_ORDERS["featured"])

    cursor.execute(
        query,
        parameters,
    )

    activities = cursor.fetchall()

    connection.close()

    return activities


def get_activity_categories(
    destination,
):
    connection = get_connection()
    cursor = connection.cursor()

    destination_search = (
        "%"
        + (
            destination.strip()
            if destination
            else ""
        )
        + "%"
    )

    cursor.execute(
        """
        SELECT DISTINCT category

        FROM activities

        WHERE LOWER(destination)
        LIKE LOWER(?)

        ORDER BY category ASC
        """,
        (
            destination_search,
        ),
    )

    rows = cursor.fetchall()

    connection.close()

    return [
        row["category"]
        for row in rows
    ]


# ============================================================
# ACTIVITY CATALOG (catalog/activities.csv)
# ============================================================

CATALOG_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "catalog",
    "activities.csv",
)


def load_activity_catalog(path=CATALOG_PATH):
    """
    Read the activity catalog CSV into tuples for INSERT OR IGNORE.

    Columns: destination, name, category, description, cost,
    rating, duration_hours, location, indoor, featured,
    best_time, tags (tags are separated by ";").
    A missing file returns an empty list (the app still works).
    """

    if not os.path.exists(path):
        return []

    rows = []

    with open(path, newline="", encoding="utf-8") as catalog_file:
        for record in csv.DictReader(catalog_file):
            rows.append(
                (
                    record["destination"].strip(),
                    record["name"].strip(),
                    record["category"].strip(),
                    record["description"].strip(),
                    float(record["cost"] or 0),
                    float(record["rating"] or 0),
                    float(record["duration_hours"] or 1),
                    record["location"].strip(),
                    int(record["indoor"] or 0),
                    int(record["featured"] or 0),
                    (record.get("best_time") or "Any time").strip(),
                    (record.get("tags") or "").strip(),
                )
            )

    return rows


def get_destinations():
    """
    Every destination that has activities, sorted A–Z.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT DISTINCT destination
        FROM activities
        ORDER BY destination ASC
        """
    )

    destinations = [row["destination"] for row in cursor.fetchall()]

    connection.close()

    return destinations


# Other names people type for countries in the catalog.
COUNTRY_ALIASES = {
    "us": "USA",
    "u.s.": "USA",
    "u.s.a.": "USA",
    "united states": "USA",
    "united states of america": "USA",
    "america": "USA",
    "uk": "United Kingdom",
    "u.k.": "United Kingdom",
    "england": "United Kingdom",
    "scotland": "United Kingdom",
    "great britain": "United Kingdom",
    "britain": "United Kingdom",
    "holland": "Netherlands",
    "the netherlands": "Netherlands",
    "uae": "United Arab Emirates",
    "korea": "South Korea",
    "czechia": "Czech Republic",
    "türkiye": "Turkey",
    "turkiye": "Turkey",
}


def _clean(text):
    return " ".join(str(text or "").strip().lower().split())


def resolve_destination(text, destinations=None):
    """
    Match a trip destination against the activity catalog.

    Returns {"kind", "matches", "same_country"}:
      kind "exact"   - a catalog destination ("Kyoto, Japan" or "Kyoto")
      kind "country" - a whole country ("Japan" -> Tokyo, Kyoto, Osaka)
      kind "none"    - not in the catalog; "same_country" lists covered
                       cities in that country, if any ("Nagano, Japan")
    """

    if destinations is None:
        destinations = get_destinations()

    entries = []
    for destination in destinations:
        city, _, country = destination.rpartition(",")
        entries.append((destination, _clean(city), _clean(country)))

    query = _clean(text)
    result = {"kind": "none", "matches": [], "same_country": [], "did_you_mean": []}

    if not query:
        return result

    query_city, comma, query_country = query.rpartition(",")
    if not comma:
        query_city, query_country = query, query
    query_city = query_city.strip()
    query_country = _clean(COUNTRY_ALIASES.get(query_country.strip(), query_country))

    # 1. Exact destination or city (country must agree when one is given).
    exact = [
        destination
        for destination, city, country in entries
        if _clean(destination) == query
        or (city == query_city and (not comma or country == query_country))
    ]
    if exact:
        result.update(kind="exact", matches=exact)
        return result

    # 2. A whole country ("Japan", "UK", "United States").
    if not comma:
        by_country = [d for d, _, country in entries if country == query_country]
        if by_country:
            result.update(kind="country", matches=by_country)
            return result

    # 3. Longer names that contain a catalog city ("New York City",
    #    "Downtown Kyoto"), with the country agreeing if given.
    contained = [
        destination
        for destination, city, country in entries
        if city
        and (city in query_city or (not comma and len(query_city) >= 4 and query_city in city))
        and (not comma or country == query_country)
    ]
    if contained:
        result.update(kind="exact", matches=contained)
        return result

    # 4. Not covered: offer cities in the same country, if any,
    #    and close spellings ("Tokio" -> Tokyo, Japan).
    result["same_country"] = [
        destination for destination, _, country in entries if country == query_country
    ]
    close_cities = difflib.get_close_matches(
        query_city, [city for _, city, _ in entries], n=3, cutoff=0.75
    )
    result["did_you_mean"] = [
        destination for destination, city, _ in entries if city in close_cities
    ]
    return result


def search_trip_activities(destination, category=None, max_cost=None, indoor_only=False, min_rating=None, **filters):
    """
    search_activities() for every catalog destination the trip resolves to,
    so "Japan" or "New York City" find the right cities.
    Extra filters (min_cost, max_duration, setting, time_of_day, tags,
    sort) are passed through. Returns (activities, resolution).
    """

    resolution = resolve_destination(destination)
    activities = []
    for match in resolution["matches"]:
        activities.extend(
            row
            for row in search_activities(match, category, max_cost, indoor_only, min_rating, **filters)
            if row["destination"] == match
        )
    return activities, resolution


# ============================================================
# SEED ACTIVITIES
# ============================================================

def seed_activities():
    """
    Built-in Rome activities plus the full catalog in catalog/activities.csv.

    INSERT OR IGNORE prevents duplicates when the
    app restarts.
    """

    activities = [
        (
            "Rome, Italy",
            "Colosseum Guided Tour",
            "History",
            "Explore the Colosseum with a guided historical tour.",
            45.00,
            4.8,
            2.5,
            "Colosseum",
            0,
            1,
        ),

        (
            "Rome, Italy",
            "Roman Forum",
            "History",
            "Walk through the ruins of ancient Rome.",
            20.00,
            4.7,
            2.0,
            "Roman Forum",
            0,
            1,
        ),

        (
            "Rome, Italy",
            "Pantheon Visit",
            "History",
            "Visit one of Rome's best preserved ancient landmarks.",
            8.00,
            4.8,
            1.0,
            "Pantheon",
            1,
            1,
        ),

        (
            "Rome, Italy",
            "Vatican Museums",
            "Art",
            "Explore major art collections and the Sistine Chapel.",
            35.00,
            4.8,
            3.0,
            "Vatican City",
            1,
            1,
        ),

        (
            "Rome, Italy",
            "Trevi Fountain Walk",
            "Sightseeing",
            "Visit the Trevi Fountain and explore the surrounding streets.",
            0.00,
            4.7,
            1.0,
            "Trevi Fountain",
            0,
            1,
        ),

        (
            "Rome, Italy",
            "Trastevere Food Tour",
            "Food",
            "Try Roman food while exploring the Trastevere neighborhood.",
            70.00,
            4.9,
            3.0,
            "Trastevere",
            0,
            1,
        ),

        (
            "Rome, Italy",
            "Villa Borghese",
            "Nature",
            "Relax and walk through one of Rome's largest parks.",
            0.00,
            4.6,
            2.0,
            "Villa Borghese",
            0,
            0,
        ),

        (
            "Rome, Italy",
            "Borghese Gallery",
            "Art",
            "Visit a major collection of Renaissance and Baroque art.",
            25.00,
            4.8,
            2.0,
            "Borghese Gallery",
            1,
            1,
        ),

        (
            "Rome, Italy",
            "Campo de' Fiori Market",
            "Food",
            "Explore a traditional market in central Rome.",
            0.00,
            4.5,
            1.0,
            "Campo de' Fiori",
            0,
            0,
        ),

        (
            "Rome, Italy",
            "Pasta Making Class",
            "Food",
            "Learn how to prepare traditional Italian pasta.",
            65.00,
            4.9,
            3.0,
            "Central Rome",
            1,
            1,
        ),

        (
            "Rome, Italy",
            "Spanish Steps Walk",
            "Sightseeing",
            "Walk through the Spanish Steps area and nearby streets.",
            0.00,
            4.6,
            1.0,
            "Spanish Steps",
            0,
            0,
        ),

        (
            "Rome, Italy",
            "Capitoline Museums",
            "Art",
            "Explore Roman history and art at the Capitoline Museums.",
            18.00,
            4.7,
            2.0,
            "Capitoline Hill",
            1,
            0,
        ),
    ]

    # Built-in rows have no best time or tags; the catalog fills them in.
    activities = [tuple(row) + ("Any time", "") for row in activities]

    # The full catalog (70+ cities) lives in catalog/activities.csv.
    activities = activities + load_activity_catalog()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.executemany(
        """
        INSERT INTO activities (
            destination,

            name,

            category,

            description,

            cost,

            rating,

            duration_hours,

            location,

            indoor,

            featured,

            best_time,

            tags
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

        -- Keep existing databases in sync with the catalog file
        -- (the row id stays the same, so saved plans keep their link).
        ON CONFLICT(destination, name) DO UPDATE SET
            category = excluded.category,
            description = excluded.description,
            cost = excluded.cost,
            rating = excluded.rating,
            duration_hours = excluded.duration_hours,
            location = excluded.location,
            indoor = excluded.indoor,
            featured = excluded.featured,
            best_time = excluded.best_time,
            tags = excluded.tags
        """,
        activities,
    )

    connection.commit()
    connection.close()


# ============================================================
# INTERNAL PLAN UPDATE
# ============================================================

def _update_plan_with_cursor(
    cursor,
    plan_id,
    trip_id,
    plan,
):
    """
    Internal helper for updating itinerary plans.

    This allows multiple updates to happen inside
    the same SQL transaction.
    """

    cursor.execute(
        """
        UPDATE itinerary_plans

        SET
            plan_type = ?,
            name = ?,
            plan_date = ?,

            start_time = ?,
            end_time = ?,

            cost = ?,

            location = ?,
            notes = ?,

            protected = ?,
            protection_reason = ?

        WHERE id = ?
        AND trip_id = ?
        """,
        (
            plan.get(
                "plan_type",
                "Activity",
            ),

            plan.get(
                "name",
                "",
            ),

            str(
                plan.get(
                    "plan_date",
                    "",
                )
            ),

            plan.get(
                "start_time",
                "",
            ),

            plan.get(
                "end_time",
                "",
            ),

            float(
                plan.get(
                    "cost",
                    0,
                )
                or 0
            ),

            plan.get(
                "location",
                "",
            ),

            plan.get(
                "notes",
                "",
            ),

            int(
                bool(
                    plan.get(
                        "protected",
                        False,
                    )
                )
            ),

            plan.get(
                "protection_reason",
                "",
            ),

            plan_id,
            trip_id,
        ),
    )

    if cursor.rowcount != 1:

        raise ValueError(
            f"Itinerary plan {plan_id} "
            "could not be updated."
        )


# ============================================================
# CHANGE HISTORY
# ============================================================

def get_trip_change_history(
    trip_id,
    include_undone=True,
):
    connection = get_connection()
    cursor = connection.cursor()

    if include_undone:

        cursor.execute(
            """
            SELECT *
            FROM change_history

            WHERE trip_id = ?

            ORDER BY
                created_at DESC,
                id DESC
            """,
            (
                trip_id,
            ),
        )

    else:

        cursor.execute(
            """
            SELECT *
            FROM change_history

            WHERE trip_id = ?
            AND undone = 0

            ORDER BY
                created_at DESC,
                id DESC
            """,
            (
                trip_id,
            ),
        )

    history = cursor.fetchall()

    connection.close()

    return history


def get_recent_changes(
    user_id,
    limit=5,
):
    """
    The newest itinerary changes across all of a user's trips,
    for the Dashboard's Recent Activity feed.
    """

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            change_history.*,
            trips.trip_name AS trip_name
        FROM change_history

        JOIN trips
            ON trips.id = change_history.trip_id

        WHERE trips.user_id = ?

        ORDER BY
            change_history.created_at DESC,
            change_history.id DESC

        LIMIT ?
        """,
        (
            user_id,
            int(limit),
        ),
    )

    rows = cursor.fetchall()

    connection.close()

    return rows


def get_change_history_item(
    change_id,
    trip_id,
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM change_history

        WHERE id = ?
        AND trip_id = ?
        """,
        (
            change_id,
            trip_id,
        ),
    )

    item = cursor.fetchone()

    connection.close()

    return item


# ============================================================
# ATOMIC ITINERARY CHANGE
# ============================================================

def apply_itinerary_change_set(
    trip_id,
    original_primary,
    proposed_primary,
    connected_changes=None,
    summary="Itinerary updated",
):
    """
    Apply the user's primary edit and all approved
    connected-plan changes as one transaction.

    Either everything succeeds or everything is
    rolled back.
    """

    if connected_changes is None:
        connected_changes = []

    connection = get_connection()
    cursor = connection.cursor()

    before_items = []
    after_items = []

    try:

        # ====================================================
        # PRIMARY PLAN
        # ====================================================

        before_primary = dict(
            original_primary
        )

        after_primary = dict(
            proposed_primary
        )

        before_primary[
            "source"
        ] = "itinerary"

        after_primary[
            "source"
        ] = "itinerary"

        before_items.append(
            before_primary
        )

        after_items.append(
            after_primary
        )

        _update_plan_with_cursor(
            cursor,
            original_primary["id"],
            trip_id,
            proposed_primary,
        )

        # ====================================================
        # CONNECTED CHANGES
        # ====================================================

        for change in connected_changes:

            original = dict(
                change["original"]
            )

            proposed = dict(
                change["proposed"]
            )

            # ------------------------------------------------
            # PROTECTED PLANS CANNOT BE AUTO-MOVED
            # ------------------------------------------------

            if bool(
                original.get(
                    "protected",
                    False,
                )
            ):

                raise ValueError(
                    "A protected connected plan "
                    "cannot be moved automatically."
                )

            # ------------------------------------------------
            # RESERVATIONS ARE NOT EDITABLE HERE
            # ------------------------------------------------

            if (
                original.get(
                    "source"
                )
                != "itinerary"
            ):

                raise ValueError(
                    "Only itinerary plans can be "
                    "automatically adjusted."
                )

            original[
                "source"
            ] = "itinerary"

            proposed[
                "source"
            ] = "itinerary"

            before_items.append(
                original
            )

            after_items.append(
                proposed
            )

            _update_plan_with_cursor(
                cursor,
                original["id"],
                trip_id,
                proposed,
            )

        # ====================================================
        # RECORD HISTORY IN SAME TRANSACTION
        # ====================================================

        before_data = json.dumps(
            before_items
        )

        after_data = json.dumps(
            after_items
        )

        cursor.execute(
            """
            INSERT INTO change_history (
                trip_id,
                action_type,
                summary,
                before_data,
                after_data,
                undone
            )
            VALUES (?, ?, ?, ?, ?, 0)
            """,
            (
                trip_id,
                "itinerary_change",
                summary,
                before_data,
                after_data,
            ),
        )

        change_id = (
            cursor.lastrowid
        )

        # ====================================================
        # COMMIT
        # ====================================================

        connection.commit()

        return {
            "success":
                True,

            "change_id":
                change_id,

            "message":
                (
                    "The itinerary change was "
                    "applied successfully."
                ),
        }

    except Exception as error:

        # ====================================================
        # ROLLBACK
        # ====================================================

        connection.rollback()

        return {
            "success":
                False,

            "change_id":
                None,

            "message":
                str(error),
        }

    finally:

        connection.close()


# ============================================================
# UNDO ITINERARY CHANGE
# ============================================================

def undo_itinerary_change(
    change_id,
    trip_id,
):
    """
    Undo the newest active itinerary change.

    All plans recorded in before_data are restored
    together inside one transaction.
    """

    connection = get_connection()
    cursor = connection.cursor()

    try:

        # ====================================================
        # GET REQUESTED CHANGE
        # ====================================================

        cursor.execute(
            """
            SELECT *
            FROM change_history

            WHERE id = ?
            AND trip_id = ?
            AND undone = 0
            """,
            (
                change_id,
                trip_id,
            ),
        )

        change = cursor.fetchone()

        if change is None:

            raise ValueError(
                "This change cannot be undone."
            )

        # ====================================================
        # ONLY NEWEST ACTIVE CHANGE CAN BE UNDONE
        # ====================================================

        cursor.execute(
            """
            SELECT id
            FROM change_history

            WHERE trip_id = ?
            AND undone = 0

            ORDER BY
                created_at DESC,
                id DESC

            LIMIT 1
            """,
            (
                trip_id,
            ),
        )

        newest = cursor.fetchone()

        if (
            newest is None
            or newest["id"]
            != change_id
        ):

            raise ValueError(
                "Only the most recent change can "
                "currently be undone."
            )

        # ====================================================
        # LOAD PREVIOUS STATE
        # ====================================================

        before_items = json.loads(
            change[
                "before_data"
            ]
        )

        # ====================================================
        # RESTORE PLANS
        # ====================================================

        for plan in before_items:

            if (
                plan.get(
                    "source"
                )
                != "itinerary"
            ):
                continue

            _update_plan_with_cursor(
                cursor,
                plan["id"],
                trip_id,
                plan,
            )

        # ====================================================
        # MARK HISTORY ITEM UNDONE
        # ====================================================

        cursor.execute(
            """
            UPDATE change_history

            SET
                undone = 1,
                undone_at = CURRENT_TIMESTAMP

            WHERE id = ?
            AND trip_id = ?
            """,
            (
                change_id,
                trip_id,
            ),
        )

        connection.commit()

        return {
            "success":
                True,

            "message":
                "The change was undone.",
        }

    except Exception as error:

        connection.rollback()

        return {
            "success":
                False,

            "message":
                str(error),
        }

    finally:

        connection.close()



def ensure_activity_columns():
    """
    Add the best-time and tags columns to older activity tables
    without deleting any data. seed_activities() fills them in.
    """

    columns = {
        "best_time": "TEXT DEFAULT 'Any time'",
        "tags": "TEXT DEFAULT ''",
    }

    with closing(get_connection()) as connection, connection:

        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(activities)"
            ).fetchall()
        }

        for column_name, definition in columns.items():
            if column_name not in existing_columns:
                connection.execute(
                    f"ALTER TABLE activities ADD COLUMN {column_name} {definition}"
                )


def ensure_trip_rule_columns():
    """
    Add Voyamesh itinerary-rule columns to older
    databases without deleting existing trip data.
    """

    columns = {
        "prevent_overlaps":
            "INTEGER DEFAULT 1",

        "max_daily_activities":
            "INTEGER DEFAULT 4",

        "keep_free_time_hours":
            "REAL DEFAULT 1.0",

        "budget_reserve":
            "REAL DEFAULT 0",
    }

    with closing(get_connection()) as connection, connection:

        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(trips)"
            ).fetchall()
        }

        for column_name, definition in columns.items():

            if column_name not in existing_columns:

                connection.execute(
                    f"""
                    ALTER TABLE trips
                    ADD COLUMN {column_name}
                    {definition}
                    """
                )

        connection.commit()


# ============================================================
# TRIP SETTINGS UPDATES (used by the DSL Racket Builder)
# ============================================================

# Only these columns may be changed through update_trip_fields().
UPDATABLE_TRIP_FIELDS = {
    "interests",
    "travel_pace",
    "max_activity_cost",
    "min_rating",
    "priorities",
    "prevent_overlaps",
    "max_daily_activities",
    "keep_free_time_hours",
    "budget_reserve",
}


def update_trip_destination(trip_id, user_id, destination):
    """
    Change a trip's destination (used by Explore's "Did you mean …?").
    Kept apart from update_trip_fields so AI-generated programs can
    never change where a trip goes. The trip must belong to the user.
    """

    destination = str(destination or "").strip()
    if not destination:
        return False

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            "UPDATE trips SET destination = ? WHERE id = ? AND user_id = ?",
            (destination, trip_id, user_id),
        )
        return cursor.rowcount > 0


def update_trip_fields(
    trip_id,
    user_id,
    fields,
):
    """
    Update selected preference / rule columns of one trip.

    Column names come from a fixed whitelist, never from user
    or AI text, and the trip must belong to the user.

    Returns True when a trip row was updated.
    """

    clean = {
        key: value
        for key, value in fields.items()
        if key in UPDATABLE_TRIP_FIELDS
    }

    if not clean:
        return False

    assignments = ", ".join(
        f"{column} = ?"
        for column in clean
    )

    with closing(get_connection()) as connection, connection:

        cursor = connection.execute(
            f"""
            UPDATE trips
            SET {assignments}
            WHERE id = ?
            AND user_id = ?
            """,
            (
                *clean.values(),
                trip_id,
                user_id,
            ),
        )

        updated = cursor.rowcount > 0

    return updated


# ============================================================
# AI ACTIVITY LOG
# ============================================================
#
# Every AI request is recorded with the prompt, the raw AI output,
# the validated result, and the human decision. This supports the
# Paradigm Auditing Department's requirement to keep records of
# prompts, AI-assisted work, reviewed versions, and explanations.

def ensure_ai_tables():

    with closing(get_connection()) as connection, connection:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                tool TEXT NOT NULL,
                mode TEXT,

                request_text TEXT NOT NULL,
                provider TEXT,
                raw_output TEXT,
                result_data TEXT,

                decision TEXT DEFAULT 'Pending',
                decision_note TEXT,

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP,
                decided_at TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """
        )


def log_ai_activity(
    user_id,
    tool,
    request_text,
    provider="",
    raw_output="",
    result_data=None,
    mode="",
):
    """
    Record one AI request. Returns the new log id.
    """

    ensure_ai_tables()

    with closing(get_connection()) as connection, connection:

        cursor = connection.execute(
            """
            INSERT INTO ai_activity_log (
                user_id,
                tool,
                mode,
                request_text,
                provider,
                raw_output,
                result_data
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                tool,
                mode,
                request_text,
                provider,
                raw_output,
                json.dumps(result_data or {}),
            ),
        )

        return cursor.lastrowid


def set_ai_activity_decision(
    log_id,
    user_id,
    decision,
    note="",
):
    """
    Store the human decision: Approved, Rejected, or Applied.
    """

    with closing(get_connection()) as connection, connection:

        connection.execute(
            """
            UPDATE ai_activity_log
            SET
                decision = ?,
                decision_note = ?,
                decided_at = CURRENT_TIMESTAMP
            WHERE id = ?
            AND user_id = ?
            """,
            (
                decision,
                note,
                log_id,
                user_id,
            ),
        )


def get_ai_activity(
    user_id,
    tool=None,
    decision=None,
    limit=25,
):
    ensure_ai_tables()

    query = """
        SELECT *
        FROM ai_activity_log
        WHERE user_id = ?
    """

    parameters = [user_id]

    if tool:
        query += " AND tool = ?"
        parameters.append(tool)

    if decision:
        query += " AND decision = ?"
        parameters.append(decision)

    query += " ORDER BY id DESC LIMIT ?"
    parameters.append(int(limit))

    connection = get_connection()

    rows = connection.execute(
        query,
        parameters,
    ).fetchall()

    connection.close()

    return rows
