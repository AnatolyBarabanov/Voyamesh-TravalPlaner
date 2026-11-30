"""
Voyamesh Systems company knowledge.

Facts the Company Structuring Assistant relies on: the eight
departments from Step 5 (Organizational Structure), how they
collaborate, the two supporting AI agents, and the real software
components of the Voyamesh application.

Both the AI prompt and the offline planner read from here, and AI
output is checked against these names.
"""


CEO = "CEO / Software Architect"


DEPARTMENTS = {
    "General Software Development": [
        "Develop the front end and back end of the web application.",
        "Create and maintain user accounts and traveler profiles.",
        "Develop trip-planning and itinerary features.",
        "Develop features for flights, accommodations, activities, schedules, and budgets.",
        "Connect the application to the database.",
        "Integrate approved AI features into the main application.",
        "Develop and maintain trip-modification features.",
        "Fix bugs and maintain existing software.",
        "Work with QA to test new and updated features.",
    ],
    "Racket Development": [
        "Develop programs using Racket.",
        "Develop the Trip Preference DSL.",
        "Develop the Itinerary Rules DSL.",
        "Define the syntax and rules for both DSLs.",
        "Create example programs using the DSLs.",
        "Test the DSLs with different travel-planning situations.",
        "Document how the DSLs work.",
        "Work with the DSL Racket Builder for AI-assisted development.",
        "Work with Paradigm Auditing to review Racket and functional-programming work.",
    ],
    "Technological R&D": [
        "Research new software-development technologies.",
        "Research technologies related to travel planning.",
        "Research APIs and external services that could support the application.",
        "Explore AI technologies for personalization and recommendations.",
        "Research possible improvements to the user experience.",
        "Evaluate whether new technologies are useful and appropriate for the company.",
        "Share relevant findings with the AI and General Software Development departments.",
    ],
    "Administrative": [
        "Maintain company and project documentation.",
        "Organize schedules and deadlines.",
        "Support communication between departments.",
        "Maintain important company records.",
        "Track company objectives and project progress.",
        "Help organize meetings and project planning.",
        "Support the CEO / Software Architect with administrative tasks.",
    ],
    "Quality Assurance": [
        "Test the main web application.",
        "Test trip creation and modification.",
        "Test schedules, budgets, and other calculations.",
        "Test database operations.",
        "Test input validation and error handling.",
        "Test AI-assisted features and recommendations.",
        "Test how different parts of the application work together.",
        "Identify and document software bugs.",
        "Report problems to the appropriate development department.",
        "Retest features after problems have been corrected.",
    ],
    "Marketing & Sales": [
        "Research traveler needs and expectations.",
        "Research competing travel-planning products.",
        "Help determine how Voyamesh Systems can differentiate its software.",
        "Develop the company's brand and marketing message.",
        "Promote the company's travel-planning software.",
        "Collect feedback from potential users.",
        "Explore possible customers and partnerships.",
        "Communicate important customer needs and feedback to the appropriate departments.",
    ],
    "AI": [
        "Develop AI-assisted personalization features.",
        "Help the system understand traveler preferences.",
        "Support personalized travel and activity recommendations.",
        "Help identify parts of a trip that may be affected when plans change.",
        "Suggest possible alternatives and adjustments.",
        "Integrate AI capabilities with the main software system.",
        "Support and manage AI tools and agents used by other departments.",
        "Work with QA to test AI-assisted functionality.",
        "Work with Paradigm Auditing to review AI-generated and AI-assisted work.",
        "Keep humans involved in reviewing important AI-assisted decisions and development work.",
    ],
    "Paradigm Auditing": [
        "Review the imperative, object-oriented, functional, and declarative work.",
        "Verify that all four required paradigms are meaningfully represented.",
        "Review AI-generated and AI-assisted code.",
        "Compare AI-assisted solutions with original solutions when required.",
        "Identify errors, weaknesses, or inappropriate uses of a programming paradigm.",
        "Document corrections and explanations.",
        "Maintain records of prompts, original work, AI-assisted work, reviewed versions, and explanations.",
        "Apply the required auditing rubric when evaluating solutions.",
    ],
}


COLLABORATIONS = [
    ("Technological R&D", "AI",
     "R&D provides research that helps evaluate new technologies."),
    ("Technological R&D", "General Software Development",
     "R&D shares findings that can improve the application."),
    ("AI", "General Software Development",
     "AI builds AI capabilities; General Software Development integrates approved features."),
    ("General Software Development", "Quality Assurance",
     "Developers hand over features for testing; QA reports problems to fix."),
    ("AI", "Quality Assurance",
     "QA tests AI-assisted functionality and reports unexpected behavior."),
    ("Racket Development", "Paradigm Auditing",
     "Paradigm Auditing reviews Racket and functional-programming work."),
    ("AI", "Paradigm Auditing",
     "Paradigm Auditing reviews AI-assisted work and documents comparisons."),
    ("Paradigm Auditing", "Quality Assurance",
     "They coordinate when a problem involves both correctness and how a solution was developed."),
]


AI_AGENTS = {
    "Company Structuring Assistant":
        "Helps organize departments, project plans, and documentation. "
        "The CEO / Software Architect makes the final decisions.",
    "DSL Racket Builder":
        "Helps write, check, and explain DSL programs. Racket Development "
        "reviews and tests its suggestions.",
}


PARADIGMS = [
    "Imperative (Python)",
    "Object-Oriented (Python)",
    "Functional (Racket)",
    "Declarative (SQL)",
]


# ------------------------------------------------------------
# Real application components
#
# keywords  -> words in a feature request that point to it
# files     -> where the work happens
# owner     -> responsible department
# paradigm  -> main paradigm involved
# step      -> implementation step template ({feature} is filled in)
# test      -> testing template
# risk      -> what could go wrong
# ------------------------------------------------------------

COMPONENTS = {
    "Database (SQLite)": {
        "keywords": ["save", "store", "database", "table", "column", "history",
                     "remember", "persist", "record", "favorite", "saved",
                     "track", "log", "account", "protect", "lock", "flag"],
        "files": ["database.py"],
        "owner": "General Software Development",
        "paradigm": "Declarative (SQL)",
        "step": "Add the SQLite table or columns that {feature} needs, with a "
                "migration helper (like ensure_trip_rule_columns) so existing "
                "databases keep their data.",
        "test": "Database: create, read, update, and delete the new data; "
                "confirm one user cannot read another user's rows.",
        "risk": "Schema changes must not break existing databases or trips.",
    },
    "Domain Models": {
        "keywords": ["model", "object", "class", "entity", "traveler", "type"],
        "files": ["models.py"],
        "owner": "General Software Development",
        "paradigm": "Object-Oriented (Python)",
        "step": "Extend the domain classes in models.py so {feature} is "
                "represented as part of the Trip / ItineraryPlan model.",
        "test": "Model: object methods return correct values for normal and "
                "empty data.",
        "risk": "Keep validation inside the objects instead of the views.",
    },
    "Authentication & Accounts": {
        "keywords": ["login", "log in", "password", "account", "sign up",
                     "register", "profile", "share", "sharing", "permission"],
        "files": ["auth.py"],
        "owner": "General Software Development",
        "paradigm": "Imperative (Python)",
        "step": "Update auth.py and account checks so {feature} only exposes "
                "data the signed-in user owns.",
        "test": "Accounts: logged-out users and other accounts cannot reach "
                "the new feature's data.",
        "risk": "Any data shown to other people needs explicit permission.",
    },
    "Create Trip Workflow": {
        "keywords": ["create trip", "new trip", "trip creation", "setup",
                     "step", "wizard", "onboarding", "draft"],
        "files": ["views/create_trip.py"],
        "owner": "General Software Development",
        "paradigm": "Imperative (Python)",
        "step": "Add the {feature} inputs to the Create Trip workflow and "
                "show them on the Review step.",
        "test": "Create Trip: values entered in the UI reach SQLite unchanged.",
        "risk": "The multi-step form must keep values when moving back and forth.",
    },
    "Itinerary": {
        "keywords": ["itinerary", "plan", "schedule", "day", "time", "activity",
                     "reservation", "booking", "calendar", "move", "edit",
                     "protect", "protected", "lock"],
        "files": ["views/itinerary.py", "services/trip_service.py"],
        "owner": "General Software Development",
        "paradigm": "Imperative (Python)",
        "step": "Update the Itinerary page so travelers can use {feature} "
                "on individual plans and reservations.",
        "test": "Itinerary: plans display in date/time order and edits save "
                "correctly.",
        "risk": "Itinerary edits must still go through Change Preview.",
    },
    "Change Engine": {
        "keywords": ["change", "modify", "move", "conflict", "overlap",
                     "preview", "undo", "affected", "adjust", "protect",
                     "protected", "lock", "alternative", "replace"],
        "files": ["services/change_service.py", "views/change_center.py"],
        "owner": "General Software Development",
        "paradigm": "Imperative (Python)",
        "step": "Teach the Change Engine about {feature}: check it while "
                "analyzing a change and explain the effect in Change Preview.",
        "test": "Change Engine: a flexible plan can move, a protected plan is "
                "never moved automatically, and Undo restores the original.",
        "risk": "Protected plans must never be changed without the user's approval.",
    },
    "Budget Service": {
        "keywords": ["budget", "cost", "price", "money", "spend", "expense",
                     "currency", "reserve", "cheap", "afford", "split"],
        "files": ["services/budget_service.py", "views/budget.py"],
        "owner": "General Software Development",
        "paradigm": "Imperative (Python)",
        "step": "Route all {feature} money calculations through "
                "budget_service.calculate_budget so every page agrees.",
        "test": "Budget: totals, remaining budget, and reserve warnings are "
                "correct, including $0 and over-budget cases.",
        "risk": "Do not calculate money separately in individual pages.",
    },
    "Explore & Recommendations": {
        "keywords": ["explore", "recommend", "recommendation", "suggest",
                     "discover", "search", "filter", "rating", "category",
                     "activities", "indoor", "rank", "personalize"],
        "files": ["views/explore.py", "services/recommendation_service.py",
                  "racket/recommendation_engine.rkt"],
        "owner": "Racket Development",
        "paradigm": "Functional (Racket)",
        "step": "Add {feature} to the Explore filters and pass it to the "
                "Racket recommendation engine as JSON; keep the Python "
                "fallback in sync.",
        "test": "Recommendations: Racket and the Python fallback rank the "
                "17 Rome activities the same way, and Why This Fits explains "
                "the new factor.",
        "risk": "Never show raw scores; explain recommendations in plain language.",
    },
    "Trip Preference DSL": {
        "keywords": ["preference", "interest", "pace", "priority", "relaxed",
                     "taste", "style", "dsl"],
        "files": ["racket/trip_preference_dsl.rkt",
                  "services/preference_dsl_service.py"],
        "owner": "Racket Development",
        "paradigm": "Functional (Racket)",
        "step": "If {feature} is a traveler preference, add a command to the "
                "Trip Preference DSL interpreter and its Python bridge.",
        "test": "DSL #1: rackunit tests for the new command, including "
                "invalid values.",
        "risk": "Changing the grammar requires updating the DSL Racket Builder validator.",
    },
    "Itinerary Rules DSL": {
        "keywords": ["rule", "rules", "limit", "free time", "max", "maximum",
                     "constraint", "overlap", "reserve", "dsl"],
        "files": ["racket/itinerary_rules_dsl.rkt",
                  "services/itinerary_rules_service.py"],
        "owner": "Racket Development",
        "paradigm": "Functional (Racket)",
        "step": "If {feature} is an itinerary rule, add a command to the "
                "Itinerary Rules DSL and connect its result to the Change Engine.",
        "test": "DSL #2: rackunit tests plus a Python bridge test with the "
                "rule enabled and disabled.",
        "risk": "Changing the grammar requires updating the DSL Racket Builder validator.",
    },
    "Trip Health & Dashboard": {
        "keywords": ["health", "warning", "dashboard", "overview", "progress",
                     "status", "summary", "notification", "alert"],
        "files": ["services/trip_service.py", "views/dashboard.py",
                  "views/trip_overview.py"],
        "owner": "General Software Development",
        "paradigm": "Imperative (Python)",
        "step": "Surface {feature} in Trip Health so the Dashboard and Trip "
                "Overview show its status without opening other pages.",
        "test": "Trip Health: the right success / warning message appears "
                "for each state.",
        "risk": "Warnings should be specific and actionable, not noisy.",
    },
    "AI Services": {
        "keywords": [" ai", "ai ", "assistant", "chat", "natural language",
                     "ask voyamesh", "smart", "generate", "llm", "gpt", "claude"],
        "files": ["ai/ai_provider.py", "views/ai_tools.py"],
        "owner": "AI",
        "paradigm": "Object-Oriented (Python)",
        "step": "Implement the AI part of {feature} behind ai_provider.py; "
                "AI output is validated, previewed, and approved before it "
                "changes anything.",
        "test": "AI: normal input, malformed AI output, and provider failure "
                "all produce safe results (with the offline fallback).",
        "risk": "AI must suggest, never silently change trip data.",
    },
    "Interface & Styles": {
        "keywords": ["ui", "page", "button", "screen", "layout", "theme",
                     "dark", "design", "display", "show", "view", "map",
                     "photo", "image", "mobile"],
        "files": ["app.py", "styles.py"],
        "owner": "General Software Development",
        "paradigm": "Imperative (Python)",
        "step": "Build the {feature} screen with the shared Voyamesh styles "
                "and keep the simple global sidebar.",
        "test": "Interface: works in light and dark themes and at narrow widths.",
        "risk": "Do not add trip-specific items to the global sidebar.",
    },
}

ALWAYS_TEST = "Run the full automated test suite (python -m unittest) to catch regressions."
