"""
Project settings: folders, download links and years.

Everything that could change lives here, so the rest of the code never repeats a
hard-coded value. ("Hard-coded" means typed directly into the code in many places.)

Example
-------
In January 2027, Iowa will probably open a new dataset for the new year. We then add
one line to ``DATASETS``, and the download code works for 2027 without other changes.

Names in CAPITAL LETTERS are constants: the code reads them but never changes them.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Folders
# ---------------------------------------------------------------------------
# __file__ is this file. The first .parent is the package folder (iowa_spirits/),
# the second .parent is the project folder. Built this way, the paths work no matter
# where Python is started from.
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"        # not on GitHub, see .gitignore
RAW_DIR = DATA_DIR / "raw"             # files exactly as Iowa publishes them

# ---------------------------------------------------------------------------
# Iowa's open data portal
# ---------------------------------------------------------------------------
# Each year of sales is a separate dataset with its own number.
# The page of a dataset is https://data.iowa.gov/catalog/dataset/<number>
DATASETS = {
    2020: 1257,
    2021: 1258,
    2022: 1259,
    2023: 1260,
    2024: 1261,
    2025: 1262,
    2026: 1263,
}

# {dataset} is a gap that the code fills in, for example with 1263.
# The link ends with .csv, but the server sends a ZIP file.
DOWNLOAD_URL = "https://idh-be.iowa.gov/api/v1/datasets/{dataset}/rows.csv"

# ---------------------------------------------------------------------------
# Download settings
# ---------------------------------------------------------------------------
REQUEST_TIMEOUT = 120                  # seconds without an answer before we give up
# The User-Agent tells the server which program is asking.
# Some public servers refuse programs that do not look like a browser.
REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0"}
CHUNK_SIZE = 1_000_000                 # bytes in one piece: 1,000,000 bytes = 1 MB

# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
# Campari America's supplier number in Iowa's data (the column vendor_number).
# It is text, not a number: we never add or multiply it, we only compare it.
CAMPARI_VENDOR = "619"
