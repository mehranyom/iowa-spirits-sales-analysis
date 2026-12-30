"""
The project's own errors.

Python already has many errors, such as ``ValueError``. We add two, because they tell
us at once which kind of problem we have:

- ``DataLoadError``: "I could not get the data."
- ``CheckError``: "I have the data, but something in it is wrong."

A data problem should give one clear sentence. A mistake in our code should still show
the long technical message (the *traceback*), because we need it to find the mistake.

Example
-------
>>> try:
...     raise DataLoadError("The file for 2026 is missing.")
... except DataLoadError as err:
...     print(f"Data problem: {err}")
Data problem: The file for 2026 is missing.
"""


class DataLoadError(Exception):
    """
    A file is missing, cannot be downloaded, or is damaged.

    Example: there is no internet connection, or the ZIP file is broken.
    """


class CheckError(Exception):
    """
    The data is loaded, but a check failed.

    Example: Iowa's file has 2,243,625 lines, but our table has 2,243,600.
    """
