-- models/bronze/bronze_reviews.sql
-- Couche Bronze : Ingestion brute des avis clients depuis le fichier CSV

{{ config(
    materialized='view',
    schema='bronze'
) }}

SELECT
    listing_id::INTEGER             AS listing_id,
    date::DATE                      AS review_date,
    reviewer_name::VARCHAR          AS reviewer_name,
    comments::VARCHAR               AS comments,
    sentiment::VARCHAR              AS sentiment,
    current_timestamp               AS ingested_at
FROM read_csv_auto('{{ env_var("AIRBNB_DATA_PATH", "../data") }}/reviews.csv')