"""
DB Viewer
=========
Simple utility to inspect the readings stored by the BACnet client.

Usage:
    python db_viewer.py [--db readings.db] [--tail 20] [--watch]
"""

import sqlite3
import argparse
import time
import os


def print_table(rows, headers):
    if not rows:
        print("  (no rows)")
        return
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))
    fmt = "  " + "  ".join(f"{{:<{w}}}" for w in col_widths)
    sep = "  " + "  ".join("-" * w for w in col_widths)
    print(fmt.format(*headers))
    print(sep)
    for row in rows:
        print(fmt.format(*[str(c) for c in row]))


def show(db_path: str, tail: int):
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)

    # Summary stats
    rows = conn.execute("""
        SELECT object_name,
               COUNT(*)         AS readings,
               ROUND(MIN(present_value),2) AS min_val,
               ROUND(AVG(present_value),2) AS avg_val,
               ROUND(MAX(present_value),2) AS max_val,
               units,
               MAX(timestamp)   AS last_seen
        FROM bacnet_readings
        GROUP BY object_name
    """).fetchall()
    print("\n── Summary ─────────────────────────────────────────────────────────────")
    print_table(rows, ["Object", "Count", "Min", "Avg", "Max", "Units", "Last seen"])

    # Latest readings
    rows = conn.execute(f"""
        SELECT id, timestamp, object_name,
               ROUND(present_value, 2) AS value, units
        FROM bacnet_readings
        ORDER BY id DESC
        LIMIT {tail}
    """).fetchall()
    print(f"\n── Last {tail} readings ──────────────────────────────────────────────────")
    print_table(rows[::-1], ["ID", "Timestamp", "Object", "Value", "Units"])
    print()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="View BACnet readings database")
    parser.add_argument("--db",    default="readings.db")
    parser.add_argument("--tail",  type=int, default=20, help="rows to show")
    parser.add_argument("--watch", action="store_true",  help="refresh every 5 s")
    args = parser.parse_args()

    if args.watch:
        while True:
            os.system("clear")
            show(args.db, args.tail)
            time.sleep(5)
    else:
        show(args.db, args.tail)
