-- Check duplicate business keys
-- Expected result: 0 rows
SELECT
    rate_date,
    base_currency,
    quote_currency,
    COUNT(*) AS record_count
FROM
    fx_rates
GROUP BY
    rate_date,
    base_currency,
    quote_currency
HAVING
    COUNT(*) > 1;
-- Check invalid exchange rates
    -- Expected result: 0 rows
SELECT
    rate_date,
    base_currency,
    quote_currency,
    rate
FROM
    fx_rates
WHERE
    rate IS NULL
    OR rate <= 0
    OR rate = 'Nan' :: numeric;
-- Check unexpected currencies
    -- Expected result: 0 rows
SELECT
    rate_date,
    base_currency,
    quote_currency,
    rate
FROM
    fx_rates
WHERE
    base_currency <> 'EUR'
    OR quote_currency NOT IN (
        'USD',
        'GBP',
        'JPY'
    );
-- Check number of quote currencies per observed day
    -- Expected result: 0 rows
SELECT
    rate_date,
    COUNT(
        DISTINCT quote_currency
    ) AS quote_count
FROM
    fx_rates
WHERE
    base_currency = 'EUR'
GROUP BY
    rate_date
HAVING
    COUNT(
        DISTINCT quote_currency
    ) <> 3;
-- Find missing expected quotes on observed days
    -- Expected result: 0 rows
    WITH expected_quotes AS (
        SELECT
            quote_currency
        FROM
            (
                VALUES
                    ('USD'),
                    ('GBP'),
                    ('JPY')
            ) AS q(quote_currency)
    ),
    observed_dates AS (
        SELECT
            DISTINCT rate_date
        FROM
            fx_rates
        WHERE
            base_currency = 'EUR'
    )
SELECT
    d.rate_date,
    'EUR' AS base_currency,
    q.quote_currency
FROM
    observed_dates AS d
    CROSS JOIN expected_quotes AS q
    LEFT JOIN fx_rates AS f
    ON f.rate_date = d.rate_date
    AND f.base_currency = 'EUR'
    AND f.quote_currency = q.quote_currency
WHERE
    f.rate_date IS NULL
ORDER BY
    d.rate_date,
    q.quote_currency;
-- Find missing weekday observations (candidates)
    -- Review ECB publication holidays before treating as failures
    WITH expected_dates AS (
        SELECT
            DAY :: DATE AS rate_date
        FROM
            generate_series(
                '2026-12-1' :: DATE,
                '2026-12-18' :: DATE,
                INTERVAL '1 day'
            ) AS DAY
        WHERE
            EXTRACT(
                isodow
                FROM
                    DAY
            ) BETWEEN 1
            AND 5
    )
SELECT
    d.rate_date
FROM
    expected_dates AS d
    LEFT JOIN fx_rates AS f
    ON f.rate_date = d.rate_date
    AND f.base_currency = 'EUR'
WHERE
    f.rate_date IS NULL
ORDER BY
    d.rate_date;
-- DQ07: Find missing expected ECB publication dates
    -- TARGET calendar coverage: 2026 only
    -- Valid range with complete data: 0 rows
    WITH params AS (
        SELECT
            DATE '2026-12-01' AS start_date,
            DATE '2026-12-18' AS end_date
    ),
    valid_params AS (
        SELECT
            *
        FROM
            params
        WHERE
            start_date >= DATE '2026-01-01'
            AND end_date <= DATE '2026-12-31'
            AND start_date <= end_date
            AND end_date < (
                CURRENT_TIMESTAMP AT TIME ZONE 'Europe/Berlin'
            ) :: DATE
    ),
    closing_days AS (
        SELECT
            closing_date
        FROM
            (
                VALUES
                    (
                        DATE '2026-01-01'
                    ),
                    (
                        DATE '2026-04-03'
                    ),
                    (
                        DATE '2026-04-06'
                    ),
                    (
                        DATE '2026-05-01'
                    ),
                    (
                        DATE '2026-12-25'
                    ),
                    (
                        DATE '2026-12-26'
                    )
            ) AS C(closing_date)
    ),
    expected_dates AS (
        SELECT
            p.start_date + s.day_offset AS rate_date
        FROM
            valid_params AS p
            CROSS JOIN LATERAL generate_series(
                0,
                p.end_date - p.start_date
            ) AS s(day_offset)
        WHERE
            EXTRACT(
                isodow
                FROM
                    p.start_date + s.day_offset
            ) BETWEEN 1
            AND 5
            AND NOT EXISTS (
                SELECT
                    1
                FROM
                    closing_days AS C
                WHERE
                    C.closing_date = p.start_date + s.day_offset
            )
    ),
    missing_dates AS (
        SELECT
            d.rate_date
        FROM
            expected_dates AS d
            LEFT JOIN fx_rates AS f
            ON f.rate_date = d.rate_date
            AND f.base_currency = 'EUR'
        WHERE
            f.rate_date IS NULL
    )
SELECT
    'MISSING_DATE' AS issue,
    rate_date
FROM
    missing_dates
UNION ALL
SELECT
    'INVALID_RANGE' AS issue,
    NULL :: DATE AS rate_date
FROM
    params
WHERE
    NOT EXISTS (
        SELECT
            1
        FROM
            valid_params
    )
ORDER BY
    rate_date;
SELECT
    COUNT(*) AS total_rows,
    COUNT(
        DISTINCT rate_date
    ) AS observed_days,
    MIN(rate_date) AS first_date,
    MAX(rate_date) AS last_date
FROM
    fx_rates;
