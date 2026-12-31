"""
Tests for the database code. They use tiny CSV files and a database in memory.

We know the right answers because we can add them up by hand.

Run all tests from the project folder:

    python -m pytest
"""

import pytest

from iowa_spirits import config
from iowa_spirits.database import (check_lines, load_raw, open_database, run_sql_file,
                                   years_on_disk)
from iowa_spirits.errors import CheckError, DataLoadError
from scripts.build_database import build

HEADER = "store_no,ordered_on,vendor_number,sales_dollars\n"


@pytest.fixture
def raw_folder(tmp_path):
    """
    Make a small copy of data/raw/ with two years, 2025 and 2026.

    2026 has two files, as in the real data, and the second one has its columns in
    another order.

    Returns
    -------
    pathlib.Path
        The folder.
    """
    for dataset in ("1262", "1263"):
        (tmp_path / dataset).mkdir()
    (tmp_path / "1262" / "a.csv").write_text(HEADER + "6242,2025-11-03,619,50.00\n")
    (tmp_path / "1263" / "a.csv").write_text(
        HEADER + "010752,2026-11-02,619,100.10\n010752,2026-11-02,260,300.00\n")
    (tmp_path / "1263" / "b.csv").write_text(
        "ordered_on,store_no,vendor_number,sales_dollars\n2026-11-30,6242,619,-0.10\n")
    return tmp_path


@pytest.fixture
def con():
    """Open an empty database in memory, and close it after the test."""
    with open_database(":memory:") as connection:
        yield connection


def test_load_raw_counts_the_lines_of_each_year(con, raw_folder):
    """Every line of every file arrives in the table."""
    assert load_raw(con, [2025, 2026], raw_folder) == {2025: 1, 2026: 3}


def test_shop_number_keeps_its_zero(con, raw_folder):
    """Shop 010752 stays text. As a number it would become 10752."""
    load_raw(con, [2026], raw_folder)
    shops = con.sql("select distinct store_no from raw order by 1").fetchall()
    assert shops == [("010752",), ("6242",)]


def test_each_line_knows_its_file(con, raw_folder):
    """We can always go back from a line to the file it came from."""
    load_raw(con, [2025], raw_folder)
    assert con.sql("select dataset_id, source_file from raw").fetchall() == [("1262", "a.csv")]


def test_campari_by_month(con, raw_folder):
    """Only vendor 619 counts as Campari, and a return (-0.10) lowers the sales."""
    load_raw(con, [2025, 2026], raw_folder)
    rows = run_sql_file(con, "campari_by_month.sql", campari_vendor="619").fetchall()
    result = [(month, float(campari), float(iowa), share) for month, campari, iowa, share in rows]
    # November 2026: Campari 100.10 - 0.10 = 100, Iowa 100 + 300 = 400, share 25%
    assert result == [("2025-11", 50.0, 50.0, 100.0), ("2026-11", 100.0, 400.0, 25.0)]


def test_check_lines_names_every_wrong_year():
    """The message tells us all the problems at once, not only the first one."""
    with pytest.raises(CheckError, match="2025.*2026"):
        check_lines({2025: 1, 2026: 2}, expected={2025: 5, 2026: 5})


def test_failed_check_keeps_the_old_table(con, raw_folder, monkeypatch):
    """If the new data is wrong, the good table from before is still there."""
    con.execute("create table raw as select 'old' as note")
    monkeypatch.setattr("scripts.build_database.load_raw",
                        lambda con, years: load_raw(con, years, raw_folder))
    with pytest.raises(CheckError):
        build(con, [2026])                      # 3 lines, but config.py expects millions
    assert con.sql("select note from raw").fetchall() == [("old",)]


def test_no_files_gives_a_clear_message(tmp_path):
    """An empty folder tells the user which command to run first."""
    with pytest.raises(DataLoadError, match="download_data.py"):
        years_on_disk(tmp_path)


def test_missing_database_gives_a_clear_message(tmp_path):
    """Reading a database that does not exist tells the user what to do."""
    with pytest.raises(DataLoadError, match="build_database.py"):
        open_database(tmp_path / "nothing.duckdb", read_only=True)


def test_every_dataset_has_an_expected_number_of_lines():
    """If we add a year to DATASETS, we must not forget EXPECTED_LINES."""
    assert set(config.DATASETS) == set(config.EXPECTED_LINES)
