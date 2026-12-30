"""
Tests for the download code. They need no internet and finish in about a second.

A *test* is a small function that runs our code and checks the answer with ``assert``.
If the answer is wrong, the test fails and shows us where.

We do not want to download hundreds of MB in a test. So ``FakeResponse`` plays the role
of Iowa's server and sends a very small ZIP. This is called a *mock*.

Run all tests from the project folder:

    python -m pytest
"""

import io
import zipfile

import pytest
import requests

from iowa_spirits.errors import DataLoadError
from iowa_spirits.io_common import download
from iowa_spirits.io_iowa import dataset_number, find_csv_files, get_year


def make_zip(files):
    """
    Build a small ZIP in memory.

    Parameters
    ----------
    files : dict
        File name -> text inside the file.

    Returns
    -------
    bytes
        The content of the ZIP.

    Examples
    --------
    >>> make_zip({"a.csv": "x"})[:2]        # every ZIP starts with the letters PK
    b'PK'
    """
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return memory.getvalue()


GOOD_ZIP = make_zip({"part_1.csv": "store_no\n010752\n", "part_2.csv": "store_no\n6242\n"})


class FakeResponse:
    """
    A pretend answer from a server, with only the parts that ``download`` uses.

    Parameters
    ----------
    content : bytes
        What the server sends.
    status : int
        200 means OK, 404 means "not found".
    breaks : bool
        If True, the connection stops after the first bytes.
    """

    def __init__(self, content=b"", status=200, breaks=False):
        """Remember what this server should answer."""
        self.content, self.status, self.breaks = content, status, breaks

    def __enter__(self):
        """Allow ``with FakeResponse(...) as response``."""
        return self

    def __exit__(self, *details):
        """End of the ``with`` block. There is nothing to close."""

    def raise_for_status(self):
        """Raise an error for a bad status, as the real library does."""
        if self.status != 200:
            raise requests.HTTPError(f"{self.status} error")

    def iter_content(self, size):
        """Send the content piece by piece, or stop in the middle."""
        yield self.content[:10]
        if self.breaks:
            raise requests.ConnectionError("connection lost")
        yield self.content[10:]


@pytest.fixture
def server(monkeypatch):
    """
    Replace the real internet with a pretend server.

    A *fixture* prepares something that a test needs. ``monkeypatch`` puts the real
    ``requests.get`` back after each test.

    Returns
    -------
    dict
        ``answer`` is the next FakeResponse, ``calls`` counts the downloads.
    """
    state = {"answer": FakeResponse(GOOD_ZIP), "calls": 0}

    def fake_get(url, **options):
        """Count the call and return the prepared answer."""
        state["calls"] += 1
        return state["answer"]

    monkeypatch.setattr(requests, "get", fake_get)
    return state


# tmp_path is a new empty folder that pytest makes for each test


def test_get_year_downloads_and_unpacks(server, tmp_path):
    """A normal download gives both CSV files, with the text unchanged."""
    files = get_year(2026, folder=tmp_path)
    assert [f.name for f in files] == ["part_1.csv", "part_2.csv"]
    # The zero at the start of the shop number must still be there
    assert files[0].read_text() == "store_no\n010752\n"
    assert (tmp_path / "1263.zip").exists()


def test_second_call_does_not_download_again(server, tmp_path):
    """Files that are on disk are used again, so the server is asked only once."""
    get_year(2026, folder=tmp_path)
    get_year(2026, folder=tmp_path)
    assert server["calls"] == 1


def test_force_replaces_the_old_files(server, tmp_path):
    """With force=True we get the new files, and no old file stays behind."""
    get_year(2026, folder=tmp_path)
    server["answer"] = FakeResponse(make_zip({"new.csv": "x\n"}))
    files = get_year(2026, folder=tmp_path, force=True)
    assert [f.name for f in files] == ["new.csv"]


def test_lost_connection_leaves_no_file(server, tmp_path):
    """If the connection stops in the middle, no half-finished file stays on disk."""
    server["answer"] = FakeResponse(GOOD_ZIP, breaks=True)
    with pytest.raises(DataLoadError, match="Could not download"):
        download("https://example.com/a.zip", tmp_path / "a.zip")
    assert list(tmp_path.iterdir()) == []


def test_server_error_gives_a_clear_message(server, tmp_path):
    """An error from the server becomes our own DataLoadError."""
    server["answer"] = FakeResponse(status=404)
    with pytest.raises(DataLoadError, match="404"):
        get_year(2026, folder=tmp_path)


def test_damaged_zip_does_not_destroy_good_data(server, tmp_path):
    """A broken new ZIP is deleted, and the good files from before stay."""
    get_year(2026, folder=tmp_path)
    server["answer"] = FakeResponse(GOOD_ZIP[:60])           # only the first 60 bytes
    with pytest.raises(DataLoadError, match="damaged"):
        get_year(2026, folder=tmp_path, force=True)
    assert len(find_csv_files(2026, folder=tmp_path)) == 2
    assert not (tmp_path / "1263.zip").exists()


def test_zip_without_csv_is_refused(server, tmp_path):
    """A ZIP without a CSV file gives an error, not an empty result."""
    server["answer"] = FakeResponse(make_zip({"readme.txt": "hello"}))
    with pytest.raises(DataLoadError, match="no CSV"):
        get_year(2026, folder=tmp_path)


def test_unknown_year_is_refused():
    """A year that is not in config.py gives a clear message."""
    with pytest.raises(DataLoadError, match="1999"):
        dataset_number(1999)
