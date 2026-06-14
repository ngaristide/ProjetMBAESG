-- models/silver/silver_hosts.sql
-- Couche Silver : Nettoyage et transformation des hôtes

{{ config(
    materialized='table',
    schema='silver'
) }}

WITH source AS (
    SELECT * FROM {{ ref('bronze_hosts') }}
),

cleaned AS (
    SELECT
        id,
        TRIM(name)                                          AS name,
        CASE
            WHEN host_is_superhost = 1 THEN TRUE
            ELSE FALSE
        END                                                 AS is_superhost,
        created_at,
        updated_at,
        ingested_at,
        DATEDIFF('day', created_at::DATE, CURRENT_DATE)     AS host_seniority_days,
        CASE
            WHEN DATEDIFF('day', created_at::DATE, CURRENT_DATE) < 365  THEN 'Nouveau (< 1 an)'
            WHEN DATEDIFF('day', created_at::DATE, CURRENT_DATE) < 730  THEN 'Intermédiaire (1-2 ans)'
            WHEN DATEDIFF('day', created_at::DATE, CURRENT_DATE) < 1825 THEN 'Expérimenté (2-5 ans)'
            ELSE 'Vétéran (5+ ans)'
        END                                                 AS seniority_category
    FROM source
    WHERE id IS NOT NULL
      AND name IS NOT NULL
)

SELECT * FROM cleaned