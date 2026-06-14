-- models/gold/gold_full_moon_impact.sql
-- Couche Gold : Analyse de l'impact des nuits de pleine lune sur les avis

{{ config(
    materialized='table',
    schema='gold'
) }}

WITH reviews AS (
    SELECT * FROM {{ ref('silver_reviews') }}
),

global_stats AS (
    SELECT
        AVG(sentiment_score)                                AS global_avg_sentiment,
        COUNT(*)                                            AS total_reviews
    FROM reviews
),

moon_stats AS (
    SELECT
        is_near_full_moon,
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
        ROUND(
            100.0 * SUM(CASE WHEN sentiment = 'neutral' THEN 1 ELSE 0 END)
            / COUNT(*), 1
        )                                                   AS neutral_pct,
        AVG(comment_length)                                 AS avg_comment_length
    FROM reviews
    GROUP BY is_near_full_moon
)

SELECT
    ms.is_near_full_moon,
    CASE WHEN ms.is_near_full_moon THEN 'Période pleine lune (±3j)' ELSE 'Hors pleine lune' END AS period_label,
    ms.nb_reviews,
    ROUND(ms.avg_sentiment, 3)                              AS avg_sentiment,
    ms.positive_pct,
    ms.negative_pct,
    ms.neutral_pct,
    ROUND(ms.avg_comment_length, 1)                         AS avg_comment_length,
    ROUND(gs.global_avg_sentiment, 3)                       AS global_avg_sentiment,
    ROUND(ms.avg_sentiment - gs.global_avg_sentiment, 3)    AS sentiment_vs_global,
    ROUND(100.0 * ms.nb_reviews / gs.total_reviews, 1)      AS pct_of_total_reviews
FROM moon_stats ms
CROSS JOIN global_stats gs
ORDER BY ms.is_near_full_moon DESC