"""
Build catalog/activities.csv from the original catalog
(catalog/src/base_activities.csv) plus the source lists in
catalog/src/*.txt, and fill in the best-time and tags columns.

Source line format (one activity per line, under "## City, Country"):
    name|category|description|cost|rating|hours|location|indoor|time|tags
time: M (Morning) A (Afternoon) E (Evening) X (Any time)
tags: semicolon list of fam, book, icon, gem, rom, act

Run from the project folder:  python catalog/tools/build_catalog.py
"""

import csv
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.dirname(HERE)
CSV_PATH = os.path.join(CATALOG, "activities.csv")
BASE_PATH = os.path.join(CATALOG, "src", "base_activities.csv")

CATEGORIES = {
    "History", "Food", "Nature", "Sightseeing", "Art", "Local Culture",
    "Architecture", "Family", "Nightlife", "Museums", "Adventure",
    "Relaxation", "Shopping",
}
TIMES = {"M": "Morning", "A": "Afternoon", "E": "Evening", "X": "Any time"}
TAGS = {
    "fam": "Family friendly",
    "book": "Book ahead",
    "icon": "Iconic",
    "gem": "Hidden gem",
    "rom": "Romantic",
    "act": "Active",
}
FIELDS = [
    "destination", "name", "category", "description", "cost", "rating",
    "duration_hours", "location", "indoor", "featured", "best_time", "tags",
]


def has_word(text, words):
    """True if any of the words (or phrases) appears as a whole word."""
    return any(re.search(r"\b" + re.escape(word) + r"\b", text) for word in words)


def guess_time(row):
    """Best time of day for rows written before the column existed."""
    name = row["name"].lower()
    category = row["category"]
    if has_word(name, ("sunset", "night", "evening", "moonlight", "dinner", "show", "lights", "jazz", "bar", "bars", "music", "tango", "flamenco", "fado", "salsa", "samba", "lucha", "kung fu", "blues", "musical", "theatre", "opera", "concert", "ghost")):
        return "Evening"
    if has_word(name, ("sunrise", "breakfast", "market", "day trip", "hike", "trek", "safari", "climb")):
        return "Morning"
    if category == "Nightlife":
        return "Evening"
    if category in ("Nature", "Adventure", "History", "Museums", "Art", "Architecture"):
        return "Morning"
    if category in ("Relaxation", "Shopping"):
        return "Afternoon"
    return "Any time"


def guess_tags(row):
    """Tags for rows written before the column existed."""
    name = row["name"].lower()
    tags = []
    if row["category"] == "Family" or has_word(name, ("zoo", "aquarium", "park", "garden", "gardens", "beach", "universal", "disney", "penguin", "deer", "elephant", "giraffe")):
        tags.append("Family friendly")
    if row["featured"] == "1":
        tags.append("Iconic")
    if has_word(name, ("class", "workshop", "day trip", "tour", "show", "cruise", "safari", "climb", "ceremony")) and float(row["cost"] or 0) >= 40:
        tags.append("Book ahead")
    if has_word(name, ("sunset", "gondola", "wine", "cruise", "lagoon", "romantic", "dinner")):
        tags.append("Romantic")
    if row["category"] == "Adventure" or has_word(name, ("hike", "bike", "kayak", "kayaking", "climb", "surf", "trek", "walk")):
        tags.append("Active")
    return tags


def auto_tags(row, tags):
    """Tags every row gets from its data."""
    tags = list(tags)
    if float(row["cost"] or 0) == 0 and "Free" not in tags:
        tags.append("Free")
    if row["indoor"] == "1" and "Rainy day" not in tags:
        tags.append("Rainy day")
    return tags


def read_sources():
    rows, problems = [], []
    for path in sorted(glob.glob(os.path.join(CATALOG, "src", "*.txt"))):
        city = None
        for number, line in enumerate(open(path, encoding="utf-8"), 1):
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if line.startswith("## "):
                city = line[3:].strip()
                continue
            parts = line.split("|")
            where = f"{os.path.basename(path)}:{number}"
            if len(parts) != 10:
                problems.append(f"{where}: expected 10 fields, got {len(parts)}")
                continue
            name, category, description, cost, rating, hours, location, indoor, time, tags = parts
            if category not in CATEGORIES:
                problems.append(f"{where}: unknown category {category!r}")
            if time not in TIMES:
                problems.append(f"{where}: unknown time {time!r}")
            codes = [t for t in tags.split(";") if t]
            for code in codes:
                if code not in TAGS:
                    problems.append(f"{where}: unknown tag {code!r}")
            rows.append({
                "destination": city, "name": name.strip(), "category": category,
                "description": description.strip(), "cost": cost, "rating": rating,
                "duration_hours": hours, "location": location.strip(),
                "indoor": indoor, "featured": "0", "best_time": TIMES.get(time, "Any time"),
                "tags": [TAGS[c] for c in codes if c in TAGS],
            })
    return rows, problems


def main():
    # Always start from the original catalog, so the build can be re-run.
    existing = list(csv.DictReader(open(BASE_PATH, encoding="utf-8")))
    known = {(r["destination"], r["name"].lower()) for r in existing}
    cities = {r["destination"] for r in existing}

    new_rows, problems = read_sources()
    for row in new_rows:
        key = (row["destination"], row["name"].lower())
        if row["destination"] not in cities:
            problems.append(f"{row['name']}: city {row['destination']!r} is not in the catalog")
        if key in known:
            problems.append(f"duplicate: {row['destination']} / {row['name']}")
        known.add(key)

    if problems:
        print("\n".join(problems))
        sys.exit(1)

    output = []
    for row in existing:
        row = dict(row)
        if not row.get("best_time"):
            row["best_time"] = guess_time(row)
        tags = row["tags"].split(";") if row.get("tags") else guess_tags(row)
        row["tags"] = ";".join(auto_tags(row, tags))
        output.append(row)
    for row in new_rows:
        row["tags"] = ";".join(auto_tags(row, row["tags"]))
        output.append(row)

    output.sort(key=lambda r: (r["destination"], -int(r["featured"] or 0), r["name"]))
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in output:
            writer.writerow({field: row.get(field, "") for field in FIELDS})

    print(f"{len(output)} activities written ({len(new_rows)} new).")


if __name__ == "__main__":
    main()
