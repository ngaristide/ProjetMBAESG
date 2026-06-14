-- models/bronze/bronze_listings.sql
-- Couche Bronze : Ingestion brute des logements depuis le fichier JSON

{{ config(
    materialized='view',
    schema='bronze'
) }}

SELECT
    id::INTEGER                     AS id,
    listing_url::VARCHAR            AS listing_url,
    name::VARCHAR                   AS name,
    room_type::VARCHAR              AS room_type,
    minimum_nights::INTEGER         AS minimum_nights,
    host_id::INTEGER                AS host_id,
    price::VARCHAR                  AS price,
    created_at::TIMESTAMP           AS created_at,
    updated_at::TIMESTAMP           AS updated_at,
    current_timestamp               AS ingested_at
FROM read_json_auto('{{ env_var("AIRBNB_DATA_PATH", "../data") }}/listings.json')