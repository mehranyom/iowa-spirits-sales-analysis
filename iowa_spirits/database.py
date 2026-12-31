"""
Work with the DuckDB database: open it, run our SQL files, load and check the lines.

DuckDB is a database that lives in one file, ``data/iowa_spirits.duckdb``. There is no
server to start. If the file is lost or wrong, we delete it and build it again.

The SQL is not in this file. It lives in the folder ``sql/``, so that it is easy to read
and to show. Python only opens the database and runs those files in the right order.

Example
-------
Ask the database a question::

    from iowa_spirits.database import open_database, run_sql_file

    with open_database(read_only=True) as con:
        run_sql_file(con, "campari_by_month.sql", campari_vendor="619").show()

``con`` is short for *connection*: the open line between Python and the database.
"""

from pathlib import Path

import duckdb

from .config import DATABASE_FILE, DATASETS, EXPECTED_LINES, RAW_DIR, SQL_DIR
from .errors import CheckError, DataLoadError
from .io_common import short_path
from .io_iowa import find_csv_files


def open_database(path=DATABASE_FILE, read_only=False):
    """
    Open the database file. DuckDB creates it if it does not exist yet.

    Parameters
    ----------
    path : pathlib.Path or str, optional
        The database file. The tests use ``":memory:"``, a database without a file.
    read_only : bool, optional
        If True, we can ask questions but cannot change anything. Use it for analysis.

    Returns
    -------
    duckdb.DuckDBPyConnection
        The connection. Use it with ``with``, so it is closed at the end.

    Raises
    ------
    DataLoadError
        If the file does not exist (read_only), or another program is using it.

    Examples
    --------
    >>> with open_database(":memory:") as con:
    ...     con.sql("select 1 + 1").fetchall()      # a list of rows: one row, one value
    [(2,)]
    """
    if read_only and not Path(path).exists():
        raise DataLoadError(
            f"{short_path(path)} does not exist yet. "
            "Run this first: python scripts/build_database.py"
        )
    try:
        return duckdb.connect(str(path), read_only=read_only)
    except duckdb.IOException as err:
        # Only one program at a time can change a DuckDB file
        raise DataLoadError(
            f"Could not open {short_path(path)}: {err}. "
            "Close other programs that use it, and try again."
        ) from err


def run_sql_file(con, name, folder=SQL_DIR, **variables):
    """
    Run one of our SQL files.

    Parameters
    ----------
    con : duckdb.DuckDBPyConnection
        The open database.
    name : str
        The file name, for example ``"01_load.sql"``.
    folder : pathlib.Path, optional
        The folder with the SQL files.
    **variables
        Values for the SQL file. The SQL reads them with ``getvariable('name')``.

    Returns
    -------
    duckdb.DuckDBPyRelation or None
        The result table, or None if the SQL only creates something.

    Examples
    --------
    ::

        run_sql_file(con, "campari_by_month.sql", campari_vendor="619").show()
    """
    for key, value in variables.items():
        # The ? keeps the value separate from the SQL text. This is the safe way:
        # a value with a quote inside, such as O'Brien, cannot break the SQL.
        con.execute(f"set variable {key} = ?", [value])
    return con.sql((Path(folder) / name).read_text(encoding="utf-8"))


def years_on_disk(folder=RAW_DIR):
    """
    List the years that are downloaded and unpacked.

    Parameters
    ----------
    folder : pathlib.Path, optional
        The folder with the raw data.

    Returns
    -------
    list of int
        For example ``[2024, 2025, 2026]``.

    Raises
    ------
    DataLoadError
        If there are no files at all.

    Examples
    --------
    ::

        years_on_disk()     # [2024, 2025, 2026]
    """
    years = [year for year in sorted(DATASETS) if find_csv_files(year, folder)]
    if not years:
        raise DataLoadError(
            f"There are no CSV files in {short_path(folder)}. "
            "Run this first: python scripts/download_data.py 2024 2025 2026"
        )
    return years


def load_raw(con, years, folder=RAW_DIR):
    """
    Put the CSV files of some years into the table ``raw``. An old ``raw`` is replaced.

    Parameters
    ----------
    con : duckdb.DuckDBPyConnection
        The open database.
    years : list of int
        For example ``[2024, 2025, 2026]``.
    folder : pathlib.Path, optional
        The folder with the raw data.

    Returns
    -------
    dict
        Year -> number of lines in the table.

    Examples
    --------
    ::

        load_raw(con, [2026])       # {2026: 2243625}
    """
    files = [str(path) for year in years for path in find_csv_files(year, folder)]
    run_sql_file(con, "01_load.sql", csv_files=files)
    counted = dict(con.sql("select dataset_id, count(*) from raw group by dataset_id").fetchall())
    # The table knows the dataset number as text ("1263"). We want the year (2026).
    return {year: counted.get(str(DATASETS[year]), 0) for year in years}


def check_lines(lines, expected=EXPECTED_LINES):
    """
    Compare the lines we loaded with the lines we expect. Say nothing if all is good.

    Parameters
    ----------
    lines : dict
        Year -> lines in our table, from ``load_raw``.
    expected : dict, optional
        Year -> lines that Iowa's files should have.

    Raises
    ------
    CheckError
        If one or more years have a different number. The message names all of them.

    Examples
    --------
    >>> check_lines({2026: 100}, expected={2026: 100})
    >>> check_lines({2026: 98}, expected={2026: 100})
    Traceback (most recent call last):
        ...
    iowa_spirits.errors.CheckError: Wrong number of lines. 2026: 98, expected 100 (-2).
    """
    problems = [
        # :, writes 2243625 as 2,243,625 and + always shows the sign
        f"{year}: {count:,}, expected {expected[year]:,} ({count - expected[year]:+,})"
        for year, count in lines.items() if count != expected[year]
    ]
    if problems:
        raise CheckError(f"Wrong number of lines. {'; '.join(problems)}.")
