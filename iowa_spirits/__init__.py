"""
iowa_spirits: Campari America's sales in Iowa, from the raw files to the forecast.

This file makes the folder a Python *package*: a group of files that belong together.
Other code can then write, for example, ``from iowa_spirits import config``.

Modules
-------
config      folders, links, years and other settings
errors      DataLoadError and CheckError, the project's own errors
io_common   download helper and short paths for messages ("io" = input/output)
io_iowa     get Iowa's sales files: download, unpack, find
database    open the DuckDB database, run our SQL files, load and check the lines

The scripts in ``scripts/`` use these modules to run each step.
"""
