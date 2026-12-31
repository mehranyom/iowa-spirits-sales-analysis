-- Step 2 of the pipeline: put all CSV files into one table called raw.
--
-- Rule: we never change this table. If a later step has a mistake, we can always
-- start again from here.
--
-- Every column stays text (all_varchar). If DuckDB guessed the types, shop 010752
-- would become the number 10752 and lose its zero. We choose the types in 02_clean.sql.
--
-- csv_files is a list of files. database.py fills it in before it runs this file.

create or replace table raw as
select
    * exclude (filename),                       -- all of Iowa's columns, as they are

    -- Two columns of our own, to know where each line came from.
    -- Example: .../1263/iowa_liquor_sales_2026_1263_rows_part_0001.csv
    parse_filename(filename) as source_file,    -- the file name without the folders
    parse_path(filename)[-2] as dataset_id      -- the folder name: 1263
from read_csv(
    getvariable('csv_files'),
    all_varchar = true,                         -- every column is text
    header = true,                              -- the first line has the column names
    union_by_name = true,                       -- match columns by name, not by position
    filename = true                             -- add the file name to each line
);
