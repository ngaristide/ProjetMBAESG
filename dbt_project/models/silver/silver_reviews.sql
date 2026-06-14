-- models/silver/silver_reviews.sql
-- Couche Silver : Nettoyage et enrichissement des avis

{{ config(
    materialized='table',
    schema='silver'
) }}

WITH source AS (
    SELECT * FROM {{ ref('bronze_reviews') }}
),

full_moon AS (
    SELECT full_moon_date FROM {{ ref('bronze_full_moon_dates') }}
),

enriched AS (
    SELECT
        r.listing_id,
        r.review_date,
        r.reviewer_name,
        TRIM(r.comments)                                    AS comments,
        LOWER(TRIM(r.sentiment))                            AS sentiment,
        r.ingested_at,
        EXTRACT(YEAR FROM r.review_date)::INTEGER           AS review_year,
        EXTRACT(MONTH FROM r.review_date)::INTEGER          AS review_month,
        EXTRACT(DOW FROM r.review_date)::INTEGER            AS review_day_of_week,
        STRFTIME(r.review_date, '%B')                       AS review_month_name,
        CASE r.sentiment
            WHEN 'positive' THEN  1
            WHEN 'neutral'  THEN  0
            WHEN 'negative' THEN -1
            ELSE 0
        END                                                 AS sentiment_score,
        LENGTH(TRIM(r.comments))                            AS comment_length,
        CASE
            WHEN EXISTS (
                SELECT 1 FROM full_moon fm
                WHERE ABS(DATEDIFF('day', r.review_date, fm.full_moon_date)) <= 3
            ) THEN TRUE
            ELSE FALSE
        END                                                 AS is_near_full_moon,
        (
            SELECT MIN(ABS(DATEDIFF('day', r.review_date, fm.full_moon_date)))
            FROM full_moon fm
        )                                                   AS days_to_nearest_full_moon
    FROM source r
    WHERE r.listing_id IS NOT NULL
      AND r.review_date IS NOT NULL
      AND r.sentiment IS NOT NULL
)

SELECT * FROM enriched