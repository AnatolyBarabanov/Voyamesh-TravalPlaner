"""
Regions and destinations shown on the dashboard under Explore Destinations.
(No Streamlit import, so tests can check them against the catalog.)
"""

# Destinations shown under "Explore Destinations", grouped by region.
# Choosing one opens Create Trip with the destination filled in.
# Every one of these has activities in catalog/activities.csv.
EXPLORE_REGIONS = {
    "Europe": [
        "Rome, Italy",
        "Paris, France",
        "Barcelona, Spain",
        "Santorini, Greece",
        "London, United Kingdom",
        "Prague, Czech Republic",
    ],
    "Americas": [
        "New York, USA",
        "Philadelphia, USA",
        "Mexico City, Mexico",
        "Rio de Janeiro, Brazil",
        "Cusco, Peru",
        "Vancouver, Canada",
    ],
    "Asia": [
        "Tokyo, Japan",
        "Kyoto, Japan",
        "Seoul, South Korea",
        "Bangkok, Thailand",
        "Singapore, Singapore",
        "Bali, Indonesia",
    ],
    "Africa & Middle East": [
        "Marrakech, Morocco",
        "Cairo, Egypt",
        "Cape Town, South Africa",
        "Nairobi, Kenya",
        "Dubai, United Arab Emirates",
        "Istanbul, Turkey",
    ],
    "Oceania": [
        "Sydney, Australia",
        "Melbourne, Australia",
        "Auckland, New Zealand",
        "Queenstown, New Zealand",
        "Honolulu, USA",
        "Bali, Indonesia",
    ],
}

# Kept for code that expects one flat list (default region).
EXPLORE_DESTINATIONS = EXPLORE_REGIONS["Europe"]
