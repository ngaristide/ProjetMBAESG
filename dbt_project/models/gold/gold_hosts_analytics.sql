-- models/gold/gold_hosts_analytics.sql
-- Couche Gold : Indicateurs agrégés par hôte

{{ config(
    materialized='table',
    schema='gold'
) }}

WITH hosts AS (
    SELECT * FROM {{ ref('silver_hosts') }}
),

listings AS (
    SELECT * FROM {{ ref('silver_listings') }}
),

reviews AS (
    SELECT * FROM {{ ref('silver_reviews') }}
),

host_listings AS (
    SELECT
        host_id,
        COUNT(*)                                            AS nb_listings,
        AVG(price_usd)                                      AS avg_price_usd,
        MIN(price_usd)                                      AS min_price_usd,
        MAX(price_usd)                                      AS max_price_usd,
        SUM(CASE WHEN room_type = 'Entire home/apt' THEN 1 ELSE 0 END) AS nb_entire_homes,
        SUM(CASE WHEN room_type = 'Private room'    THEN 1 ELSE 0 END) AS nb_private_rooms,
        SUM(CASE WHEN room_type = 'Shared room'     THEN 1 ELSE 0 END) AS nb_shared_rooms
    FROM listings
    GROUP BY host_id
),

host_reviews AS (
    SELECT
        l.host_id,
        COUNT(r.listing_id)                                 AS total_reviews,
        AVG(r.sentiment_score)                              AS avg_sentiment_score,
        ROUND(
            100.0 * SUM(CASE WHEN r.sentiment = 'positive' THEN 1 ELSE 0 END)
            / NULLIF(COUNT(*), 0), 1
        )                                                   AS positive_rate_pct
    FROM reviews r
    JOIN listings l ON r.listing_id = l.id
    GROUP BY l.host_id
)

SELECT
    h.id                                                    AS host_id,
    h.name                                                  AS host_name,
    h.is_superhost,
    h.host_seniority_days,
    h.seniority_category,
    COALESCE(hl.nb_listings, 0)                             AS nb_listings,
    COALESCE(hl.avg_price_usd, 0)                           AS avg_price_usd,
    COALESCE(hl.min_price_usd, 0)                           AS min_price_usd,
    COALESCE(hl.max_price_usd, 0)                           AS max_price_usd,
    COALESCE(hl.nb_entire_homes, 0)                         AS nb_entire_homes,
    COALESCE(hl.nb_private_rooms, 0)                        AS nb_private_rooms,
    COALESCE(hl.nb_shared_rooms, 0)                         AS nb_shared_rooms,
    COALESCE(hr.total_reviews, 0)                           AS total_reviews,
    COALESCE(hr.avg_sentiment_score, 0)                     AS avg_sentiment_score,
    COALESCE(hr.positive_rate_pct, 0)                       AS positive_rate_pct,
    ROUND(COALESCE(hl.avg_price_usd, 0) *