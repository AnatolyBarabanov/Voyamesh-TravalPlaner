from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import List, Optional


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_float(value):
    """
    Convert a value to float safely.
    """

    try:
        return float(value or 0)

    except (
        ValueError,
        TypeError,
    ):
        return 0.0


def safe_int(value):
    """
    Convert a value to int safely.
    """

    try:
        return int(value or 0)

    except (
        ValueError,
        TypeError,
    ):
        return 0


# ============================================================
# TRAVELER
# ============================================================

@dataclass
class Traveler:
    """
    Represents a traveler using Voyamesh.

    Preferences can later be connected to the
    Trip Preference DSL and recommendation engine.
    """

    name: str

    interests: List[str] = field(
        default_factory=list
    )

    travel_pace: str = ""

    spending_style: str = ""

    max_activity_cost: float = 0.0

    min_rating: float = 0.0


    def add_interest(
        self,
        interest,
    ):
        """
        Add an interest without creating duplicates.
        """

        clean_interest = str(
            interest
        ).strip()

        if (
            clean_interest
            and clean_interest
            not in self.interests
        ):
            self.interests.append(
                clean_interest
            )


    def remove_interest(
        self,
        interest,
    ):
        """
        Remove an interest if it exists.
        """

        if interest in self.interests:

            self.interests.remove(
                interest
            )


    def prefers_category(
        self,
        category,
    ):
        """
        Check whether the traveler is interested
        in a category.
        """

        clean_category = str(
            category
        ).strip().lower()

        return any(
            str(interest).strip().lower()
            == clean_category

            for interest
            in self.interests
        )


# ============================================================
# ACTIVITY
# ============================================================

@dataclass
class Activity:
    """
    Represents an activity that Voyamesh can
    recommend to a traveler.
    """

    name: str

    destination: str

    category: str

    description: str = ""

    cost: float = 0.0

    rating: float = 0.0

    duration_hours: float = 1.0

    location: str = ""

    indoor: bool = False

    featured: bool = False

    activity_id: Optional[int] = None


    def is_within_budget(
        self,
        maximum_cost,
    ):
        """
        Check whether the activity is within the
        traveler's activity budget.
        """

        if maximum_cost is None:
            return True

        maximum_cost = safe_float(
            maximum_cost
        )

        return (
            safe_float(
                self.cost
            )
            <= maximum_cost
        )


    def meets_rating(
        self,
        minimum_rating,
    ):
        """
        Check whether the activity meets the
        requested minimum rating.
        """

        if minimum_rating is None:
            return True

        minimum_rating = safe_float(
            minimum_rating
        )

        return (
            safe_float(
                self.rating
            )
            >= minimum_rating
        )


    def matches_interest(
        self,
        interests,
    ):
        """
        Check whether the activity category matches
        one of the traveler's interests.
        """

        category = str(
            self.category
        ).strip().lower()

        return any(
            str(interest).strip().lower()
            == category

            for interest
            in interests
        )


    @classmethod
    def from_row(
        cls,
        row,
    ):
        """
        Create an Activity object from a SQLite row
        or dictionary.
        """

        data = dict(row)

        return cls(
            activity_id=data.get(
                "id"
            ),

            destination=data.get(
                "destination",
                "",
            ),

            name=data.get(
                "name",
                "",
            ),

            category=data.get(
                "category",
                "",
            ),

            description=data.get(
                "description",
                "",
            ),

            cost=safe_float(
                data.get(
                    "cost"
                )
            ),

            rating=safe_float(
                data.get(
                    "rating"
                )
            ),

            duration_hours=safe_float(
                data.get(
                    "duration_hours",
                    1,
                )
            ),

            location=data.get(
                "location",
                "",
            ),

            indoor=bool(
                data.get(
                    "indoor",
                    False,
                )
            ),

            featured=bool(
                data.get(
                    "featured",
                    False,
                )
            ),
        )


# ============================================================
# ITINERARY PLAN
# ============================================================

@dataclass
class ItineraryPlan:
    """
    Represents one scheduled item inside a trip.
    """

    name: str

    plan_type: str = "Activity"

    plan_date: str = ""

    start_time: str = ""

    end_time: str = ""

    cost: float = 0.0

    location: str = ""

    notes: str = ""

    protected: bool = False

    protection_reason: str = ""

    plan_id: Optional[int] = None

    trip_id: Optional[int] = None


    def protect(
        self,
        reason="",
    ):
        """
        Protect the plan from automatic movement.
        """

        self.protected = True
        self.protection_reason = (
            reason.strip()
            if reason
            else ""
        )


    def unprotect(self):
        """
        Make the plan flexible again.
        """

        self.protected = False
        self.protection_reason = ""


    def can_auto_move(self):
        """
        Voyamesh may only automatically propose
        moving a plan when it is not protected.
        """

        return not self.protected


    def duration_minutes(self):
        """
        Return the duration of the plan in minutes.

        Returns 0 when the times cannot be parsed.
        """

        if (
            not self.start_time
            or not self.end_time
        ):
            return 0

        try:

            start = datetime.strptime(
                str(
                    self.start_time
                ),
                "%H:%M",
            )

            end = datetime.strptime(
                str(
                    self.end_time
                ),
                "%H:%M",
            )

            difference = (
                end - start
            )

            return max(
                int(
                    difference.total_seconds()
                    / 60
                ),
                0,
            )

        except (
            ValueError,
            TypeError,
        ):
            return 0


    def to_dict(self):
        """
        Convert the object into the structure used
        by our database and change engine.
        """

        return {
            "id":
                self.plan_id,

            "trip_id":
                self.trip_id,

            "plan_type":
                self.plan_type,

            "name":
                self.name,

            "plan_date":
                self.plan_date,

            "start_time":
                self.start_time,

            "end_time":
                self.end_time,

            "cost":
                safe_float(
                    self.cost
                ),

            "location":
                self.location,

            "notes":
                self.notes,

            "protected":
                bool(
                    self.protected
                ),

            "protection_reason":
                self.protection_reason,

            "source":
                "itinerary",
        }


    @classmethod
    def from_row(
        cls,
        row,
    ):
        """
        Create an ItineraryPlan from a SQLite row
        or dictionary.
        """

        data = dict(row)

        return cls(
            plan_id=data.get(
                "id"
            ),

            trip_id=data.get(
                "trip_id"
            ),

            plan_type=data.get(
                "plan_type",
                "Activity",
            ),

            name=data.get(
                "name",
                "",
            ),

            plan_date=str(
                data.get(
                    "plan_date",
                    "",
                )
            ),

            start_time=data.get(
                "start_time",
                "",
            ),

            end_time=data.get(
                "end_time",
                "",
            ),

            cost=safe_float(
                data.get(
                    "cost"
                )
            ),

            location=data.get(
                "location",
                "",
            ),

            notes=data.get(
                "notes",
                "",
            ),

            protected=bool(
                data.get(
                    "protected",
                    False,
                )
            ),

            protection_reason=data.get(
                "protection_reason",
                "",
            ),
        )


# ============================================================
# TRIP
# ============================================================

@dataclass
class Trip:
    """
    Represents a Voyamesh trip.

    A Trip connects the destination, budget,
    preferences, priorities, and itinerary plans.
    """

    trip_name: str

    destination: str

    start_date: str

    end_date: str

    travelers: int = 1

    total_budget: float = 0.0

    flight_cost: float = 0.0

    accommodation_cost: float = 0.0

    other_fixed_costs: float = 0.0

    flight_booked: bool = False

    accommodation_booked: bool = False

    spending_style: str = ""

    interests: List[str] = field(
        default_factory=list
    )

    travel_pace: str = ""

    max_activity_cost: float = 0.0

    min_rating: float = 0.0

    priorities: List[str] = field(
        default_factory=list
    )

    must_do: List[str] = field(
        default_factory=list
    )

    additional_notes: str = ""

    status: str = "Planning"

    # Itinerary rules (sent to the Racket Itinerary Rules DSL)
    prevent_overlaps: bool = True

    max_daily_activities: int = 4

    keep_free_time_hours: float = 1.0

    budget_reserve: float = 0.0

    trip_id: Optional[int] = None

    user_id: Optional[int] = None

    itinerary: List[
        ItineraryPlan
    ] = field(
        default_factory=list
    )


    def fixed_costs(self):
        """
        Return known fixed trip costs.
        """

        return (
            safe_float(
                self.flight_cost
            )
            +
            safe_float(
                self.accommodation_cost
            )
            +
            safe_float(
                self.other_fixed_costs
            )
        )


    def itinerary_cost(self):
        """
        Return the total cost of itinerary plans
        currently attached to this object.
        """

        return sum(
            safe_float(
                plan.cost
            )

            for plan
            in self.itinerary
        )


    def planned_cost(self):
        """
        Return fixed costs plus itinerary costs.
        """

        return (
            self.fixed_costs()
            +
            self.itinerary_cost()
        )


    def remaining_budget(self):
        """
        Return the remaining trip budget.
        """

        return (
            safe_float(
                self.total_budget
            )
            -
            self.planned_cost()
        )


    def is_within_budget(self):
        """
        Check whether current planned costs are
        within the total trip budget.
        """

        return (
            self.remaining_budget()
            >= 0
        )


    def add_plan(
        self,
        plan,
    ):
        """
        Add an ItineraryPlan to the trip.
        """

        if not isinstance(
            plan,
            ItineraryPlan,
        ):

            raise TypeError(
                "plan must be an "
                "ItineraryPlan object."
            )

        self.itinerary.append(
            plan
        )


    def remove_plan(
        self,
        plan_id,
    ):
        """
        Remove an unprotected plan from the local
        Trip object.

        Database deletion remains the responsibility
        of database.py.
        """

        for plan in self.itinerary:

            if (
                plan.plan_id
                == plan_id
            ):

                if plan.protected:

                    return False

                self.itinerary.remove(
                    plan
                )

                return True

        return False


    def protected_plans(self):
        """
        Return all protected itinerary plans.
        """

        return [
            plan

            for plan
            in self.itinerary

            if plan.protected
        ]


    def to_dict(self):
        """
        Convert Trip into the structure expected by
        database.create_trip().
        """

        return {
            "trip_name":
                self.trip_name,

            "destination":
                self.destination,

            "start_date":
                self.start_date,

            "end_date":
                self.end_date,

            "travelers":
                max(
                    safe_int(
                        self.travelers
                    ),
                    1,
                ),

            "total_budget":
                safe_float(
                    self.total_budget
                ),

            "flight_cost":
                safe_float(
                    self.flight_cost
                ),

            "accommodation_cost":
                safe_float(
                    self.accommodation_cost
                ),

            "other_fixed_costs":
                safe_float(
                    self.other_fixed_costs
                ),

            "flight_booked":
                bool(
                    self.flight_booked
                ),

            "accommodation_booked":
                bool(
                    self.accommodation_booked
                ),

            "spending_style":
                self.spending_style,

            "interests":
                list(
                    self.interests
                ),

            "travel_pace":
                self.travel_pace,

            "max_activity_cost":
                safe_float(
                    self.max_activity_cost
                ),

            "min_rating":
                safe_float(
                    self.min_rating
                ),

            "priorities":
                list(
                    self.priorities
                ),

            "must_do":
                list(
                    self.must_do
                ),

            "additional_notes":
                self.additional_notes,

            "status":
                self.status,

            "prevent_overlaps":
                bool(
                    self.prevent_overlaps
                ),

            "max_daily_activities":
                safe_int(
                    self.max_daily_activities
                ) or 4,

            "keep_free_time_hours":
                safe_float(
                    self.keep_free_time_hours
                ),

            "budget_reserve":
                safe_float(
                    self.budget_reserve
                ),
        }


    def validate(self):
        """
        Check the trip before it is saved.

        The Trip object owns its own rules (encapsulation):
        callers ask the trip whether it is valid instead of
        re-implementing these checks in every view.

        Returns a list of error messages (empty = valid).
        """

        errors = []

        if not str(self.trip_name or "").strip():
            errors.append("Enter a trip name.")

        if not str(self.destination or "").strip():
            errors.append("Enter a destination.")

        try:
            start = datetime.strptime(str(self.start_date), "%Y-%m-%d").date()
            end = datetime.strptime(str(self.end_date), "%Y-%m-%d").date()

            if end < start:
                errors.append("The end date cannot be before the start date.")

        except (ValueError, TypeError):
            errors.append("Enter valid start and end dates.")

        if safe_int(self.travelers) < 1:
            errors.append("A trip needs at least one traveler.")

        for label, value in (
            ("Total budget", self.total_budget),
            ("Flight cost", self.flight_cost),
            ("Accommodation cost", self.accommodation_cost),
            ("Other fixed costs", self.other_fixed_costs),
            ("Budget reserve", self.budget_reserve),
            ("Free time", self.keep_free_time_hours),
        ):
            if safe_float(value) < 0:
                errors.append(f"{label} cannot be negative.")

        if safe_int(self.max_daily_activities) < 1:
            errors.append("Maximum activities per day must be at least 1.")

        if (
            safe_float(self.total_budget) > 0
            and safe_float(self.budget_reserve) > safe_float(self.total_budget)
        ):
            errors.append("The budget reserve cannot be larger than the total budget.")

        return errors


    @classmethod
    def from_row(
        cls,
        row,
        plans=None,
    ):
        """
        Create a Trip (with its itinerary) from SQLite rows.
        """

        import json

        data = dict(row)

        def as_list(value):
            if isinstance(value, list):
                return value
            try:
                parsed = json.loads(value or "[]")
                return parsed if isinstance(parsed, list) else []
            except (TypeError, ValueError):
                return []

        trip = cls(
            trip_id=data.get("id"),
            user_id=data.get("user_id"),
            trip_name=data.get("trip_name", ""),
            destination=data.get("destination", ""),
            start_date=str(data.get("start_date", "")),
            end_date=str(data.get("end_date", "")),
            travelers=safe_int(data.get("travelers")) or 1,
            total_budget=safe_float(data.get("total_budget")),
            flight_cost=safe_float(data.get("flight_cost")),
            accommodation_cost=safe_float(data.get("accommodation_cost")),
            other_fixed_costs=safe_float(data.get("other_fixed_costs")),
            flight_booked=bool(data.get("flight_booked")),
            accommodation_booked=bool(data.get("accommodation_booked")),
            spending_style=data.get("spending_style") or "",
            interests=as_list(data.get("interests")),
            travel_pace=data.get("travel_pace") or "",
            max_activity_cost=safe_float(data.get("max_activity_cost")),
            min_rating=safe_float(data.get("min_rating")),
            priorities=as_list(data.get("priorities")),
            must_do=as_list(data.get("must_do")),
            additional_notes=data.get("additional_notes") or "",
            status=data.get("status") or "Planning",
            prevent_overlaps=bool(data.get("prevent_overlaps", True)),
            max_daily_activities=safe_int(data.get("max_daily_activities")) or 4,
            keep_free_time_hours=safe_float(data.get("keep_free_time_hours")),
            budget_reserve=safe_float(data.get("budget_reserve")),
        )

        for plan in plans or []:
            trip.add_plan(ItineraryPlan.from_row(plan))

        return trip