"""
Get Iowa's liquor sales files: download them, unpack them and find them on disk.

What is special about these files, handled here:

- each year is a separate dataset with its own number (2026 is dataset 1263);
- the link says ``rows.csv``, but the server sends a ZIP file;
- one ZIP can hold several CSV files, because a year has millions of lines.

After ``get_year(2026)`` the files are here::

    data/raw/1263.zip       the original download, never changed
    data/raw/1263/*.csv     the unpacked files, ready to load

Example
-------
::

    from iowa_spirits.io_iowa import get_year

    files = get_year(2026)      # downloads only if the files are not there yet
    print(len(files))           # how many CSV files the year has
"""

import shutil
import zipfile
import zlib
from pathlib import Path

from .config import DATASETS, DOWNLOAD_URL, RAW_DIR
from .errors import DataLoadError
from .io_common import download, short_path


def dataset_number(year):
    """
    Return Iowa's dataset number for one year.

    Parameters
    ----------
    year : int
        For example 2026.

    Returns
    -------
    int
        For example 1263.

    Raises
    ------
    DataLoadError
        If the year is not in ``DATASETS`` in config.py.

    Examples
    --------
    >>> dataset_number(2026)
    1263
    """
    if year not in DATASETS:
        raise DataLoadError(
            f"There is no dataset for {year}. "
            f"config.py has the years {min(DATASETS)} to {max(DATASETS)}."
        )
    return DATASETS[year]


def find_csv_files(year, folder=RAW_DIR):
    """
    List the CSV files of one year that are already on disk.

    Parameters
    ----------
    year : int
        For example 2026.
    folder : pathlib.Path, optional
        The folder with the raw data. The tests use a temporary one.

    Returns
    -------
    list of pathlib.Path
        The files in alphabetical order. The list is empty if there are none.

    Examples
    --------
    ::

        find_csv_files(2026)    # [.../data/raw/1263/<name>.csv, ...]
        find_csv_files(2020)    # [] if 2020 is not downloaded yet
    """
    return sorted((Path(folder) / str(dataset_number(year))).glob("*.csv"))


def unpack_zip(zip_path, target):
    """
    Unpack the CSV files of a ZIP into a folder, and check them for damage.

    The files go into a temporary folder first. It replaces the old folder only when
    every file is good. So old and new files never mix, and a broken ZIP cannot
    destroy good data.

    Parameters
    ----------
    zip_path : pathlib.Path
        The ZIP file.
    target : pathlib.Path
        The folder for the CSV files. If it exists, it is replaced.

    Returns
    -------
    list of pathlib.Path
        The unpacked CSV files, in alphabetical order.

    Raises
    ------
    DataLoadError
        If the ZIP is damaged, has no CSV file, or has two files with the same name.

    Examples
    --------
    ::

        unpack_zip(RAW_DIR / "1263.zip", RAW_DIR / "1263")
    """
    zip_path, target = Path(zip_path), Path(target)
    temporary = target.with_name(target.name + "_new")       # 1263 -> 1263_new
    shutil.rmtree(temporary, ignore_errors=True)             # left from a stopped run
    temporary.mkdir(parents=True)
    try:
        with zipfile.ZipFile(zip_path) as archive:
            members = [m for m in archive.infolist() if m.filename.lower().endswith(".csv")]
            if not members:
                raise DataLoadError(f"There is no CSV file in {short_path(zip_path)}.")
            for member in members:
                # Keep only the file name, without folders inside the ZIP
                csv_path = temporary / Path(member.filename).name
                if csv_path.exists():
                    raise DataLoadError(
                        f"{short_path(zip_path)} has two files called {csv_path.name}."
                    )
                # A ZIP stores a control number (CRC) for each file. Python compares
                # it while it reads, and raises BadZipFile if the file is damaged.
                with archive.open(member) as source, open(csv_path, "wb") as copy:
                    shutil.copyfileobj(source, copy)         # copies piece by piece
    except (zipfile.BadZipFile, zlib.error, EOFError) as err:
        shutil.rmtree(temporary, ignore_errors=True)
        raise DataLoadError(f"{short_path(zip_path)} is damaged: {err}.") from err
    except DataLoadError:
        shutil.rmtree(temporary, ignore_errors=True)
        raise                                                # pass the same error on

    shutil.rmtree(target, ignore_errors=True)                # remove the old files
    temporary.replace(target)                                # 1263_new -> 1263
    return sorted(target.glob("*.csv"))


def get_year(year, folder=RAW_DIR, force=False):
    """
    Make sure that the CSV files of one year are on disk, and return them.

    Parameters
    ----------
    year : int
        For example 2026.
    folder : pathlib.Path, optional
        The folder with the raw data. The tests use a temporary one.
    force : bool, optional
        If True, download again. Use it when Iowa publishes a new month.

    Returns
    -------
    list of pathlib.Path
        The CSV files of the year.

    Raises
    ------
    DataLoadError
        If the download fails or the ZIP is damaged. A damaged ZIP is deleted, so the
        next run downloads it again.

    Examples
    --------
    ::

        get_year(2026)                  # download, or use the files on disk
        get_year(2026, force=True)      # download again, to get the newest month
    """
    folder = Path(folder)
    dataset = dataset_number(year)

    files = find_csv_files(year, folder)
    if files and not force:
        return files                    # already unpacked: nothing to do

    zip_path = download(DOWNLOAD_URL.format(dataset=dataset),
                        folder / f"{dataset}.zip", force=force)
    try:
        return unpack_zip(zip_path, folder / str(dataset))
    except DataLoadError:
        zip_path.unlink(missing_ok=True)
        raise
