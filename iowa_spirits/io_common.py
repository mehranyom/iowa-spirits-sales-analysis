"""
Helpers for files and downloads. They work for any website, not only for Iowa's.

"io" means input/output: reading data in and writing data out.

Example
-------
Download one file and get back the place where it was saved::

    from iowa_spirits.config import RAW_DIR
    from iowa_spirits.io_common import download

    path = download("https://example.com/sales.zip", RAW_DIR / "sales.zip")
"""

from pathlib import Path

import requests

from .config import CHUNK_SIZE, PROJECT_DIR, REQUEST_HEADERS, REQUEST_TIMEOUT
from .errors import DataLoadError


def short_path(path):
    """
    Shorten a path for messages, so it starts at the project folder.

    A full path shows the name of the user's home folder. That is private, and it also
    makes messages long.

    Parameters
    ----------
    path : pathlib.Path or str
        Any path.

    Returns
    -------
    str
        The path inside the project, or only the file name if the file is somewhere else.

    Examples
    --------
    >>> short_path(PROJECT_DIR / "data" / "raw" / "1263.zip")
    'data/raw/1263.zip'
    >>> short_path("/another/place/file.zip")
    'file.zip'
    """
    path = Path(path)
    try:
        return path.resolve().relative_to(PROJECT_DIR).as_posix()
    except ValueError:
        # relative_to() raises ValueError when the path is not inside the project
        return path.name


def download(url, path, force=False):
    """
    Download a file once. The next calls use the copy on disk.

    The file is saved in small pieces, so a big file does not fill the memory. While it
    downloads, it has a temporary name that ends with ``.part``. It gets its real name
    only at the end, so a half-finished file never looks like a complete one.

    Parameters
    ----------
    url : str
        Where to download from.
    path : pathlib.Path or str
        Where to save the file. Missing folders are created.
    force : bool, optional
        If True, download again even if the file is already there.

    Returns
    -------
    pathlib.Path
        Where the file is on disk.

    Raises
    ------
    DataLoadError
        If the server cannot be reached, answers with an error, or stops in the middle.

    Examples
    --------
    The first call downloads the file. The second call is instant::

        download("https://example.com/sales.zip", "data/raw/sales.zip")
        download("https://example.com/sales.zip", "data/raw/sales.zip")

    Get a fresh copy, for example when a new month is published::

        download("https://example.com/sales.zip", "data/raw/sales.zip", force=True)
    """
    path = Path(path)
    if path.exists() and not force:
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")      # 1263.zip -> 1263.zip.part
    try:
        # stream=True: do not load the whole answer into memory at once.
        # "with" closes the connection at the end, also when something goes wrong.
        with requests.get(url, headers=REQUEST_HEADERS, timeout=REQUEST_TIMEOUT,
                          stream=True) as response:
            response.raise_for_status()             # 404, 500, ... become an error
            done = 0
            with open(part, "wb") as file:          # "wb" = write bytes, not text
                for chunk in response.iter_content(CHUNK_SIZE):
                    file.write(chunk)
                    done += len(chunk)
                    # \r goes back to the start of the line, so the number is
                    # replaced instead of printed again on a new line
                    print(f"\r    downloaded {done / 1_000_000:,.0f} MB", end="", flush=True)
        print()                                     # finish the progress line
    except requests.RequestException as err:
        part.unlink(missing_ok=True)                # remove the half-finished file
        # "from err" keeps the original error attached, which helps to find the cause
        raise DataLoadError(
            f"Could not download {short_path(path)} from {url}: {err}. "
            "Check your internet connection and run the same command again."
        ) from err

    part.replace(path)                              # complete: give it the real name
    return path
