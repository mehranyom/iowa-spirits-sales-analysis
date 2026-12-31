-- Campari's sales and all spirits sales in Iowa, one row for each month.
-- The December forecast needs only this small table.
--
-- campari_vendor is Campari America's supplier number, from config.py.

SELECT
    -- '2026-11-30' -> '2026-11': the first 7 letters are the year and the month
    left(ordered_on, 7) as month,

    -- Text cannot be added up, so we first turn it into a number with 2 decimals.
    -- "filter" adds up only the lines of Campari.
    sum(sales_dollars::decimal(18, 2))
        filter (where vendor_number = getvariable('campari_vendor')) as campari_dollars,

    sum(sales_dollars::decimal(18, 2)) as iowa_dollars,

    -- Market share: Campari's part of all sales, in percent
    round(100.0 * campari_dollars / iowa_dollars, 2) as campari_share_pct
FROM raw
GROUP BY month
ORDER BY month;
