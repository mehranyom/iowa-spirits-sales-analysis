"""
Step 1 of the pipeline: download Iowa's sales files into data/raw/.

A *pipeline* is a list of steps that always run in the same order, where each step uses
the result of the step before.

Run it from the project folder:

    python scripts/download_data.py 2024 2025 2026      three years
    python scripts/download_data.py 2026 --force        2026 again, for a new month
    python scripts/download_data.py --help              show the help

Years that are already on disk are skipped, so it is safe to run it again.
"""

import argparse
import sys
from pathlib import Path

# Python looks for our package next to this script, in scripts/. The package is one
# level up, so we add the project folder to the places where Python looks.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from iowa_spirits.config import DATASETS  # noqa: E402
from iowa_spirits.errors import DataLoadError  # noqa: E402
from iowa_spirits.io_iowa import find_csv_files, get_year  # noqa: E402


def read_options(arguments=None):
    """
    Read what the user typed after the name of the script.

    Parameters
    ----------
    arguments : list of str, optional
        The words to read. If None, Python uses what was typed in the terminal.

    Returns
    -------
    argparse.Namespace
        ``years`` (a list of int) and ``force`` (True or False).

    Examples
    --------
    >>> options = read_options(["2025", "2026", "--force"])
    >>> options.years
    [2025, 2026]
    >>> options.force
    True
    """
    parser = argparse.ArgumentParser(description="Download Iowa's liquor sales files.")
    # nargs="+" means one or more; choices refuses a year that we do not have
    parser.add_argument("years", nargs="+", type=int, choices=sorted(DATASETS),
                        metavar="year", help=f"{min(DATASETS)} to {max(DATASETS)}")
    parser.add_argument("--force", action="store_true",
                        help="download again, even if the files are on disk")
    return parser.parse_args(arguments)


def main():
    """
    Download each year that the user asked for, and stop with a clear message on a problem.

    Examples
    --------
    In the terminal::

        python scripts/download_data.py 2026
    """
    options = read_options()
    try:
        for year in options.years:
            print(f"{year} (dataset {DATASETS[year]})")
            if find_csv_files(year) and not options.force:
                print("    already on disk, skipped")
                continue
            files = get_year(year, force=options.force)
            print(f"    ready: {len(files)} CSV file(s) in data/raw/{DATASETS[year]}/")
    except DataLoadError as err:
        # One clear sentence for a data problem. A bug still shows the full traceback.
        print(f"\nData problem: {err}", file=sys.stderr)
        sys.exit(1)                     # 1 tells the terminal that the step failed


# True only when this file is run directly, not when a test imports it
if __name__ == "__main__":
    main()
