-- models/bronze/bronze_full_moon_dates.sql
-- Couche Bronze : Ingestion des dates de pleine lune (seed)

{{ config(
    materialized='view',
    schema='bronze'
) }}

SELECT
    full_moon_date::DATE            AS full_moon_date,
    current_timestamp               AS ingested_at
FROM {{ ref('seed_full_moon_dates') }}