-- models/gold/gold_listings_analytics.sql
-- Couche Gold : Indicateurs agrégés par logement

{{ config(
    materialized='table',
    schema='gold'
) }}

WITH listings AS (
    SELECT * FROM {{ ref('silver_listings') }}
),

reviews AS (
    SELECT * FROM {{ ref('silver_reviews') }}
),

review_stats AS (
    SELECT
        listing_id,
        COUNT(*)                                            AS total_reviews,
        AVG(sentiment_score)                                AS avg_sentiment_score,
        SUM(CASE WHEN sentiment = 'positive' THEN 1 ELSE 0 END) AS positive_reviews,
        SUM(CASE WHEN sentiment = 'neutral'  THEN 1 ELSE 0 END) AS neutral_reviews,
        SUM(CASE WHEN sentiment = 'negative' THEN 1 ELSE 0 END) AS negative_reviews,
        ROUND(
            100.0 * SUM(CASE WHEN sentiment = 'positive' THEN 1 ELSE 0 END) / COUNT(*), 1
        )                                                   AS positive_rate_pct,
        MIN(review_date)                                    AS first_review_date,
        MAX(review_date)                                    AS last_review_date
    FROM reviews
    GROUP BY listing_id
)

SELECT
    l.id                                                    AS listing_id,
    l.name                                                  AS listing_name,
    l.room_type,
    l.price_usd,
    l.price_category,
    l.minimum_nights,
    l.listing_age_days,
    l.host_id,
    COALESCE(rs.total_reviews, 0)                           AS total_reviews,
    COALESCE(rs.avg_sentiment_score, 0)                     AS avg_sentiment_score,
    COALESCE(rs.positive_reviews, 0)                        AS positive_reviews,
    COALESCE(rs.neutral_reviews, 0)                         AS neutral_reviews,
    COALESCE(rs.negative_reviews, 0)                        AS negative_reviews,
    COALESCE(rs.positive_rate_pct, 0)                       AS positive_rate_pct,
    rs.first_review_date,
    rs.last_review_date,
    ROUND(
        (COALESCE(rs.avg_sentiment_score, 0) * 50)
        + LEAST(COALESCE(rs.total_reviews, 0) * 5, 50), 1
    )                                                       AS performance_score
FROM listings l
LEFT JOIN review_stats rs ON l.id = rs.listing_id