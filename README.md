# Iowa spirits sales analysis

**Why did Campari's sales in Iowa change, and what should the sales team expect and do next month?**

In Iowa, the state is the wholesaler for spirits. Shops order from the state, and the state publishes every order line. This project uses that data to explain Campari America's monthly sales and forecast the next month.

**Status:** in progress. First step: a forecast for December 2026, published before the official number.

**Limits:** the data shows the state's sales to shops, not sales to consumers. It has no production costs or profit for Campari.

**Data:** State of Iowa, [Iowa open data portal](https://data.iowa.gov/catalog/dataset/1263), licence CC BY 4.0.

## How to run it

You need Python 3.13 (other recent versions should work too).

```bash
python3 -m venv .venv                                # a separate Python for this project
source .venv/bin/activate                            # use it in this terminal (Mac, Linux)
python -m pip install -r requirements.txt            # install the libraries
python scripts/download_data.py 2024 2025 2026       # step 1: download the data
python scripts/build_database.py                     # step 2: load it into DuckDB and check it
python -m pytest                                     # run the tests
```

## Checks so far

The table holds 7,325,220 order lines for January 2024 to November 2026, the same number as in Iowa's files. The program stops if a year has a different number of lines.

## Project structure

```
iowa_spirits/            the Python package
    config.py            folders, links, years, expected lines
    errors.py            DataLoadError, CheckError
    io_common.py         download helper
    io_iowa.py           get and unpack Iowa's files
    database.py          open DuckDB, run the SQL files, check the lines
sql/
    01_load.sql          all CSV files into one table, every column as text
    campari_by_month.sql Campari's sales and market share by month
scripts/
    download_data.py     step 1: raw files into data/raw/
    build_database.py    step 2: CSV files into data/iowa_spirits.duckdb
tests/                   tests, no internet needed
data/                    created on your computer, not on GitHub
```

*Independent project, not connected with Campari Group.*
