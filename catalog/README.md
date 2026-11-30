# Activity catalog

`activities.csv` holds the activities Voyamesh recommends: **1,137 activities in 71 cities across
42 countries** (at least 16 per city; Rome has 17).

| Column | Meaning |
|---|---|
| destination | "City, Country", the text a trip's destination is matched against |
| name | Activity name (unique within a destination) |
| category | One of the app's interests: Food, History, Museums, Nature, Shopping, Nightlife, Art, Architecture, Adventure, Relaxation, Family, Local Culture, plus Sightseeing |
| description | One short sentence |
| cost | Approximate price per person in USD (0 = free) |
| rating | 0–5 |
| duration_hours | Typical length |
| location | Neighborhood or landmark |
| indoor | 1 = indoor (used for rainy-day suggestions) |
| featured | 1 = shown first / "Featured" label |
| best_time | Morning, Afternoon, Evening or Any time |
| tags | `;`-separated: Family friendly, Free, Book ahead, Iconic, Hidden gem, Romantic, Active, Rainy day |

**Price level** ($, $$, $$$ or Free) is not stored: SQL computes it from `cost` in every search
(`PRICE_LEVEL_SQL` in `database.py`).

The places are real, well-known attractions. **Prices, ratings, best times and tags are sample
estimates for a class project, not live data**: check current details before an actual trip.

## How the file is built

`tools/build_catalog.py` builds `activities.csv` from:

- `src/base_activities.csv`: the original 577 activities, and
- `src/*.txt`: the added activities, one per line under a `## City, Country` heading:
  `name|category|description|cost|rating|hours|location|indoor|time|tags`
  (time: M, A, E or X; tags: fam, book, icon, gem, rom, act).

For the original rows it fills in `best_time` and `tags` from the name and category. Every row gets
**Free** when it costs $0 and **Rainy day** when it is indoors. Run it from the project folder:
`python catalog/tools/build_catalog.py`. It stops and lists problems on duplicates, unknown
categories or tags, or cities that are not in the catalog.

## Loading into SQLite

On startup, `database.seed_activities()` upserts this file (`INSERT … ON CONFLICT DO UPDATE`), so
existing databases pick up new rows and changed details while each activity keeps its id.
`ensure_activity_columns()` adds the `best_time` and `tags` columns to older databases.
`tests/test_catalog.py` checks the file and the search filters.
