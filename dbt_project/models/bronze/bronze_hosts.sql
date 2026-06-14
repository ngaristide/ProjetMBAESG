-- models/bronze/bronze_hosts.sql
-- Couche Bronze : Ingestion brute des hôtes depuis le fichier CSV

{{ config(
    materialized='view',
    schema='bronze'
) }}

SELECT
    id::INTEGER                     AS id,
    name::VARCHAR                   AS name,
    host_is_superhost::INTEGER      AS host_is_superhost,
    created_at::TIMESTAMP           AS created_at,
    updated_at::TIMESTAMP           AS updated_at,
    current_timestamp               AS ingested_at
FROM read_csv_auto('{{ env_var("AIRBNB_DATA_PATH", "../data") }}/hosts.csv')