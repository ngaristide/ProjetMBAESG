-- models/silver/silver_listings.sql
-- Couche Silver : Nettoyage et transformation des logements

{{ config(
    materialized='table',
    schema='silver'
) }}

WITH source AS (
    SELECT * FROM {{ ref('bronze_listings') }}
),

cleaned AS (
    SELECT
        id,
        listing_url,
        TRIM(name)                                          AS name,
        room_type,
        CASE
            WHEN minimum_nights <= 0 THEN 1
            ELSE minimum_nights
        END                                                 AS minimum_nights,
        host_id,
        CAST(
            REGEXP_REPLACE(price, '[^\d.]', '') AS FLOAT
        )                                                   AS price_usd,
        price                                               AS price_raw,
        created_at,
        updated_at,
        ingested_at,
        CASE
            WHEN id IS NULL THEN FALSE
            WHEN name IS NULL OR TRIM(name) = '' THEN FALSE
            WHEN host_id IS NULL THEN FALSE
            WHEN price IS NULL THEN FALSE
            ELSE TRUE
        END                                                 AS is_valid
    FROM source
)

SELECT
    id,
    listing_url,
    name,
    room_type,
    minimum_nights,
    host_id,
    price_usd,
    price_raw,
    created_at,
    updated_at,
    ingested_at,
    is_valid,
    CASE
        WHEN price_usd < 50  THEN 'Budget'
        WHEN price_usd < 100 THEN 'Economy'
        WHEN price_usd < 200 THEN 'Standard'
        WHEN price_usd < 350 THEN 'Premium'
        ELSE 'Luxury'
    END                                                     AS price_category,
    DATEDIFF('day', created_at::DATE, CURRENT_DATE)         AS listing_age_days
FROM cleaned
WHERE is_valid = TRUE