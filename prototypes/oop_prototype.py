"""
Prototype 2 — Object-Oriented Programming
Voyamesh Object-Oriented Trip Planner

Models the travel domain with Traveler, Trip, and Activity objects:
classes, objects, encapsulation (the traveler's private budget),
methods, responsibilities, relationships (a Trip HAS a Traveler and
HAS Activities), and abstraction.

Advantage: organizes a larger application around meaningful travel entities.
Limitation: more classes and structure than a small calculation needs.
"""


class Activity:

    def __init__(self, name, cost):
        self.name = name
        self.cost = cost

    def get_summary(self):
        return f"{self.name} (${self.cost:.2f})"


class Traveler:

    def __init__(self, name, total_budget):
        self.name = name
        self.__total_budget = total_budget  # encapsulated

    def get_budget(self):
        return self.__total_budget

    def set_budget(self, new_budget):
        if new_budget >= 0:
            self.__total_budget = new_budget


class Trip:

    def __init__(self, trip_name, traveler, hotel_cost, flight_cost):
        self.trip_name = trip_name
        self.traveler = traveler
        self.hotel_cost = hotel_cost
        self.flight_cost = flight_cost
        self.activities = []

    def add_activity(self, activity):
        self.activities.append(activity)

    def calculate_total_cost(self):
        return self.hotel_cost + self.flight_cost + sum(
            activity.cost for activity in self.activities
        )

    def remaining_budget(self):
        return self.traveler.get_budget() - self.calculate_total_cost()

    def is_within_budget(self):
        return self.calculate_total_cost() <= self.traveler.get_budget()


if __name__ == "__main__":
    toli = Traveler("Toli", 2500)
    trip = Trip("Rome Summer Trip", toli, hotel_cost=900, flight_cost=800)

    for name, cost in [("Colosseum Tour", 80), ("Vatican Museums", 60), ("Cooking Class", 120)]:
        trip.add_activity(Activity(name, cost))

    print(f"Trip: {trip.trip_name} for {trip.traveler.name}")
    for activity in trip.activities:
        print(" -", activity.get_summary())
    print(f"Total cost: ${trip.calculate_total_cost():,.2f}")
    print(f"Remaining:  ${trip.remaining_budget():,.2f}")
    print("Status:", "WITHIN BUDGET" if trip.is_within_budget() else "OVER BUDGET")

    toli.set_budget(-5)   # rejected by encapsulation
    print("Budget after invalid set_budget(-5):", toli.get_budget())
