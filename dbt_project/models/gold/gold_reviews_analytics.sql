-- models/gold/gold_reviews_analytics.sql
-- Couche Gold : Indicateurs mensuels et temporels des avis

{{ config(
    materialized='table',
    schema='gold'
) }}

WITH reviews AS (
    SELECT * FROM {{ ref('silver_reviews') }}
),

listings AS (
    SELECT id, name, room_type, price_usd FROM {{ ref('silver_listings') }}
),

monthly_stats AS (
    SELECT
        review_year,
        review_month,
        review_month_name,
        COUNT(*)                                            AS nb_reviews,
        AVG(sentiment_score)                                AS avg_sentiment,
        ROUND(
            100.0 * SUM(CASE WHEN sentiment = 'positive' THEN 1 ELSE 0 END)
            / COUNT(*), 1
        )                                                   AS positive_pct,
        ROUND(
            100.0 * SUM(CASE WHEN sentiment = 'negative' THEN 1 ELSE 0 END)
            / COUNT(*), 1
        )                                                   AS negative_pct,
        SUM(CASE WHEN is_near_full_moon THEN 1 ELSE 0 END)  AS moon_period_reviews
    FROM reviews
    GROUP BY review_year, review_month, review_month_name
)

SELECT
    ms.review_year,
    ms.review_month,
    ms.review_month_name,
    ms.nb_reviews,
    ROUND(ms.avg_sentiment, 3)                              AS avg_sentiment,
    ms.positive_pct,
    ms.negative_pct,
    ms.moon_period_reviews,
    ROUND(
        100.0 * ms.moon_period_reviews / NULLIF(ms.nb_reviews, 0), 1
    )                                                       AS moon_period_pct
FROM monthly_stats ms
ORDER BY review_year, review_month