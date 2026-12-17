"""Standalone CLI script to initialize the SQLite database and generate synthetic data."""

import argparse
from config import Config
from database.db import get_connection
from database.schema import create_tables
from database.seed import seed_database


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize Pharma Waste AI SQLite database.")
    parser.add_argument("--reset", action="store_true", help="Reset synthetic datasets to initial demo state.")
    args = parser.parse_args()

    conn = get_connection(Config.DATABASE)
    try:
        create_tables(conn)
        counts = seed_database(conn, force_reset_demo_data=args.reset)
        print(f"Database initialized at {Config.DATABASE}")
        print(f"Seeded counts: {counts}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
