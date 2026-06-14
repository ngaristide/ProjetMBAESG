-- tests/assert_price_is_positive.sql
-- Test personnalisé : tous les prix doivent être positifs

SELECT
    id,
    price_usd
FROM {{ ref('silver_listings') }}
WHERE price_usd <= 0
   OR price_usd IS NULL