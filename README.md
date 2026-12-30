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
python scripts/download_data.py 2024 2025 2026       # download the data
python -m pytest                                     # run the tests
```

## Project structure

```
iowa_spirits/            the Python package
    config.py            folders, links, years
    errors.py            DataLoadError, CheckError
    io_common.py         download helper
    io_iowa.py           get and unpack Iowa's files
scripts/
    download_data.py     step 1: raw files into data/raw/
tests/                   tests, no internet needed
data/                    created on your computer, not on GitHub
```

*Independent project, not connected with Campari Group.*
