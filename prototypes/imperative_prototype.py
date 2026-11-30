"""
Prototype 1 — Imperative Programming
Voyamesh Trip Budget & Activity Validator

Checks whether activities fit within a traveler's remaining trip budget
after flight and hotel costs. Activities are processed in order, showing
explicit state (remaining_budget), sequence, a loop, conditions, a
function, and control flow.

Advantage: the step-by-step workflow and state changes are easy to follow.
Limitation: mutable state and processing order become harder to manage as
workflows grow (reordering the activities changes which are approved).
"""


def validate_trip(trip_name, total_budget, hotel_cost, flight_cost, activities):
    remaining_budget = total_budget
    total_activity_cost = 0
    approved_activities = []
    rejected_activities = []

    remaining_budget = remaining_budget - hotel_cost
    remaining_budget = remaining_budget - flight_cost

    for activity in activities:
        name = activity["name"]
        cost = activity["cost"]

        if cost <= remaining_budget:
            approved_activities.append(name)
            total_activity_cost = total_activity_cost + cost
            remaining_budget = remaining_budget - cost
        else:
            rejected_activities.append(name)

    total_trip_cost = hotel_cost + flight_cost + total_activity_cost

    if total_trip_cost <= total_budget:
        budget_status = "WITHIN BUDGET"
    else:
        budget_status = "OVER BUDGET"

    return {
        "trip_name": trip_name,
        "total_budget": total_budget,
        "total_trip_cost": total_trip_cost,
        "remaining_budget": remaining_budget,
        "approved_activities": approved_activities,
        "rejected_activities": rejected_activities,
        "budget_status": budget_status,
    }


def print_report(result):
    print(f"Trip: {result['trip_name']}")
    print(f"Total budget:     ${result['total_budget']:,.2f}")
    print(f"Total trip cost:  ${result['total_trip_cost']:,.2f}")
    print(f"Remaining budget: ${result['remaining_budget']:,.2f}")
    print(f"Approved: {', '.join(result['approved_activities']) or 'none'}")
    print(f"Rejected: {', '.join(result['rejected_activities']) or 'none'}")
    print(f"Status: {result['budget_status']}")


if __name__ == "__main__":
    print("Test 1")
    print_report(validate_trip(
        "Rome Summer Trip", 2500, 900, 800,
        [
            {"name": "Colosseum Tour", "cost": 80},
            {"name": "Vatican Museums", "cost": 60},
            {"name": "Cooking Class", "cost": 120},
        ],
    ))
    print()
    print("Test 2")
    print_report(validate_trip(
        "Tight Budget Trip", 1800, 900, 800,
        [
            {"name": "Gelato Tasting", "cost": 40},
            {"name": "Food Tour", "cost": 70},
        ],
    ))
