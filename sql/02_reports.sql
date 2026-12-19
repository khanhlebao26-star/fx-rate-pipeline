WITH rate_history AS (
    SELECT
        rate_date,
        base_currency,
        quote_currency,
        rate,
        LAG(rate) over (
            PARTITION BY base_currency,
            quote_currency
            ORDER BY
                rate_date
        ) AS previous_rate
    FROM
        fx_rates
)
SELECT
    rate_date,
    base_currency,
    quote_currency,
    rate,
    previous_rate,
    ROUND((rate - previous_rate) / NULLIF(previous_rate, 0) * 100, 4) AS change_percent
FROM
    rate_history
ORDER BY
    base_currency,
    quote_currency,
    rate_date;
SELECT
    DATE_TRUNC(
        'month',
        rate_date
    ) :: DATE AS MONTH,
    base_currency,
    quote_currency,
    ROUND(AVG(rate), 4) AS avg_rate,
    COUNT(*) AS observation_count
FROM
    fx_rates
GROUP BY
    DATE_TRUNC(
        'month',
        rate_date
    ) :: DATE,
    base_currency,
    quote_currency
ORDER BY
    MONTH,
    base_currency,
    quote_currency;
SELECT
    rate_date,
    base_currency,
    quote_currency,
    100 :: numeric AS amount_eur,
    rate,
    ROUND(
        100 * rate,
        2
    ) AS amount_usd
FROM
    fx_rates
WHERE
    base_currency = 'EUR'
    AND quote_currency = 'USD'
    AND source = 'Frankfurter (ECB)'
ORDER BY
    rate_date DESC
LIMIT
    1;
