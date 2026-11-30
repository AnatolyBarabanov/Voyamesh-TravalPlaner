"""
Runs declarative_prototype.sql against an in-memory SQLite database and
prints each query's result. Python only loads the file and prints rows;
the logic is the SQL.
"""

import os
import sqlite3

SQL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "declarative_prototype.sql")


def load_statements():
    with open(SQL_FILE, encoding="utf-8") as handle:
        text = handle.read()
    lines = [line for line in text.splitlines() if not line.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def run():
    connection = sqlite3.connect(":memory:")
    results = []
    for statement in load_statements():
        cursor = connection.execute(statement)
        if statement.upper().startswith("SELECT"):
            results.append(cursor.fetchall())
    connection.close()
    return results


if __name__ == "__main__":
    titles = [
        "Rome + history + max $100 + min 4.5",
        "Rome + food + max $100 + min 4.5",
        "Rome activities per category",
    ]
    for title, rows in zip(titles, run()):
        print(title)
        for row in rows:
            print("  ", row)
        print()
