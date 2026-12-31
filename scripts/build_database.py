"""
Step 2 of the pipeline: put the CSV files into the database, and check them.

Run it from the project folder, after download_data.py:

    python scripts/build_database.py

It loads every year that is on disk into the table ``raw``, checks the number of lines,
and shows Campari's sales of the last months. It is safe to run it again: the table is
built again from the CSV files, and the CSV files are never changed.
"""

import sys
from pathlib import Path

# The package is one level up from scripts/, so we tell Python to look there too
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from iowa_spirits.config import CAMPARI_VENDOR, DATABASE_FILE  # noqa: E402
from iowa_spirits.database import (check_lines, load_raw, open_database,  # noqa: E402
                                   run_sql_file, years_on_disk)
from iowa_spirits.errors import CheckError, DataLoadError  # noqa: E402
from iowa_spirits.io_common import short_path  # noqa: E402


def build(con, years):
    """
    Load and check the data as one *transaction*: everything is saved, or nothing.

    A bank transfer is a daily example. Money leaves one account and arrives in the
    other. If the second part fails, the first part is cancelled too.

    Parameters
    ----------
    con : duckdb.DuckDBPyConnection
        The open database.
    years : list of int
        The years to load.

    Returns
    -------
    dict
        Year -> number of lines.

    Raises
    ------
    CheckError
        If a year has the wrong number of lines. The old table then stays as it was.

    Examples
    --------
    ::

        build(con, [2024, 2025, 2026])
    """
    con.begin()                 # start: nothing is final yet
    try:
        lines = load_raw(con, years)
        check_lines(lines)
    except Exception:
        con.rollback()          # a problem: cancel everything since begin()
        raise
    con.commit()                # all good: make it final
    return lines


def main():
    """
    Build the database, and print the lines per year and Campari's last 12 months.

    Examples
    --------
    In the terminal::

        python scripts/build_database.py
    """
    try:
        years = years_on_disk()
        print(f"Loading {', '.join(map(str, years))} ...")
        with open_database() as con:
            lines = build(con, years)
            for year, count in lines.items():
                print(f"    {year}: {count:>10,} lines, as expected")
            print(f"    total: {sum(lines.values()):>9,} lines in {short_path(DATABASE_FILE)}")

            print("\nCampari's sales, last 12 months:")
            months = run_sql_file(con, "campari_by_month.sql", campari_vendor=CAMPARI_VENDOR)
            for month, campari, _, share in months.fetchall()[-12:]:
                print(f"    {month}   ${campari:>12,.2f}   {share}% of Iowa's sales")
    except (DataLoadError, CheckError) as err:
        print(f"\nData problem: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
