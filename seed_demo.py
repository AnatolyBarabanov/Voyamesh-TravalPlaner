"""
Create a ready-made Voyamesh demo account.

    python seed_demo.py           create the demo account (once)
    python seed_demo.py --reset   delete the demo account's trips and rebuild them

Log in with:

    Email:    demo@voyamesh.com
    Password: voyamesh-demo

The Rome trip is built to show every Voyamesh feature:

* Friday (Jun 11) is deliberately over-full: 4 items above the limit of 3,
  a time overlap, and too little free time -> Trip Health, Change Center,
  and "Why is Friday too crowded?" in Ask Voyamesh all have something to say.
* Protected plans (flights, hotel, Colosseum timed entry, dinner booking)
  that the Change Engine never moves automatically.
* Open days (Jun 14 and Jun 16) for recommendations to fill.
* Itinerary rules: no overlaps, max 3 per day, 2 h free time, $300 reserve.
"""

import sys

from auth import login_user, register_user
from database import (
    create_itinerary_plan,
    create_reservation,
    create_trip,
    get_connection,
    get_user_by_email,
    get_user_trips,
    initialize_database,
)


DEMO_NAME = "Toli"
DEMO_EMAIL = "demo@voyamesh.com"
DEMO_PASSWORD = "voyamesh-demo"


ROME_TRIP = {
    "trip_name": "Rome Summer Trip",
    "destination": "Rome, Italy",
    "start_date": "2027-06-10",
    "end_date": "2027-06-17",
    "travelers": 2,
    "total_budget": 3200,
    "flight_cost": 780,
    "accommodation_cost": 1050,
    "other_fixed_costs": 60,
    "flight_booked": 1,
    "accommodation_booked": 1,
    "spending_style": "Balanced",
    "interests": ["Food", "History", "Museums", "Art"],
    "travel_pace": "Balanced",
    "max_activity_cost": 100,
    "min_rating": 4.0,
    "priorities": ["Budget", "Local Experiences"],
    "must_do": ["Colosseum", "Vatican Museums", "Pasta class"],
    "additional_notes": "Anniversary trip. Prefer mornings for big sights.",
    "status": "Planning",
    "prevent_overlaps": 1,
    "max_daily_activities": 3,
    "keep_free_time_hours": 2,
    "budget_reserve": 300,
}

ROME_RESERVATIONS = [
    {
        "reservation_type": "Flight", "name": "Flight to Rome (FCO)",
        "reservation_date": "2027-06-10", "start_time": "10:30", "end_time": "12:30",
        "cost": 0, "protected": 1,
        "protection_reason": "Non-refundable ticket (cost counted in fixed costs)",
    },
    {
        "reservation_type": "Hotel", "name": "Hotel Artemide check-in",
        "reservation_date": "2027-06-10", "start_time": "15:00", "end_time": "15:30",
        "cost": 0, "protected": 1,
        "protection_reason": "Prepaid stay (cost counted in fixed costs)",
    },
    {
        "reservation_type": "Restaurant", "name": "Dinner at Roscioli",
        "reservation_date": "2027-06-12", "start_time": "20:00", "end_time": "21:30",
        "cost": 95, "protected": 1, "protection_reason": "Anniversary dinner, already booked",
    },
    {
        "reservation_type": "Flight", "name": "Flight home",
        "reservation_date": "2027-06-17", "start_time": "14:00", "end_time": "16:30",
        "cost": 0, "protected": 1,
        "protection_reason": "Non-refundable ticket (cost counted in fixed costs)",
    },
]

ROME_PLANS = [
    # Jun 10 — arrival
    ("Local Culture", "Piazza Navona Evening Walk", "2027-06-10", "18:30", "20:00", 0, "Piazza Navona", "Easy first evening.", False, ""),
    # Jun 11 — deliberately too busy
    ("History", "Colosseum Guided Tour", "2027-06-11", "09:00", "11:30", 80, "Colosseum", "Timed entry 9:00.", True, "Timed entry already booked"),
    ("History", "Roman Forum and Palatine Hill", "2027-06-11", "12:00", "15:00", 25, "Roman Forum", "", False, ""),
    ("Food", "Trastevere Food Tour", "2027-06-11", "15:30", "18:30", 95, "Trastevere", "", False, ""),
    ("Sightseeing", "Spanish Steps Walk", "2027-06-11", "18:00", "19:00", 0, "Spanish Steps", "", False, ""),
    # Jun 12
    ("Art", "Vatican Museums", "2027-06-12", "09:30", "12:30", 60, "Vatican City", "Book skip-the-line.", False, ""),
    ("Art", "Borghese Gallery", "2027-06-12", "15:00", "17:00", 35, "Villa Borghese", "", False, ""),
    # Jun 13
    ("Food", "Pasta Making Class", "2027-06-13", "10:00", "13:00", 65, "Central Rome", "", False, ""),
    ("Architecture", "Pantheon Visit", "2027-06-13", "16:00", "17:30", 20, "Pantheon", "", False, ""),
    # Jun 15
    ("Shopping", "Campo de' Fiori Market", "2027-06-15", "09:30", "11:00", 0, "Campo de' Fiori", "", False, ""),
    ("Nightlife", "Rome Night Walking Tour", "2027-06-15", "20:30", "22:30", 45, "Central Rome", "", False, ""),
]

OTHER_TRIPS = [
    {
        "trip_name": "Paris Getaway", "destination": "Paris, France",
        "start_date": "2028-03-12", "end_date": "2028-03-18", "travelers": 2,
        "total_budget": 2800, "flight_cost": 650, "accommodation_cost": 980,
        "interests": ["Art", "Food"], "travel_pace": "Relaxed",
        "max_activity_cost": 80, "min_rating": 4.0, "status": "Planning",
    },
    {
        "trip_name": "Tokyo Adventure", "destination": "Tokyo, Japan",
        "start_date": "2028-10-05", "end_date": "2028-10-14", "travelers": 1,
        "total_budget": 4000, "interests": ["Food", "Nightlife", "Local Culture"],
        "travel_pace": "Busy", "status": "Draft",
    },
]


def delete_demo_trips(user_id):
    connection = get_connection()
    connection.execute("DELETE FROM trips WHERE user_id = ?", (user_id,))
    try:
        connection.execute("DELETE FROM ai_activity_log WHERE user_id = ?", (user_id,))
    except Exception:
        pass
    connection.commit()
    connection.close()


def main():
    initialize_database()

    reset = "--reset" in sys.argv

    user = get_user_by_email(DEMO_EMAIL)

    if user is None:
        ok, message = register_user(DEMO_NAME, DEMO_EMAIL, DEMO_PASSWORD)
        if not ok:
            print(f"Could not create the demo account: {message}")
            return
        user = get_user_by_email(DEMO_EMAIL)
        print(f"Created demo account {DEMO_EMAIL}")

    user_id = user["id"]

    if get_user_trips(user_id):
        if not reset:
            print("The demo account already has trips. Use --reset to rebuild them.")
            return
        delete_demo_trips(user_id)
        print("Deleted the old demo trips.")

    create_trip(user_id, ROME_TRIP)
    rome_id = [t for t in get_user_trips(user_id) if t["trip_name"] == ROME_TRIP["trip_name"]][0]["id"]

    for reservation in ROME_RESERVATIONS:
        create_reservation(rome_id, reservation)

    for plan_type, name, day, start, end, cost, location, notes, protected, reason in ROME_PLANS:
        create_itinerary_plan(rome_id, {
            "plan_type": plan_type, "name": name, "plan_date": day,
            "start_time": start, "end_time": end, "cost": cost,
            "location": location, "notes": notes,
            "protected": int(protected), "protection_reason": reason,
        })

    for trip in OTHER_TRIPS:
        create_trip(user_id, trip)

    assert login_user(DEMO_EMAIL, DEMO_PASSWORD) is not None

    print(
        "Demo ready: Rome (8 days, 11 plans, 4 reservations), Paris, Tokyo.\n"
        f"Log in with {DEMO_EMAIL} / {DEMO_PASSWORD}"
    )


if __name__ == "__main__":
    main()
