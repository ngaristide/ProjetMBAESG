-- tests/assert_listings_have_valid_hosts.sql
-- Test personnalisé : chaque logement doit avoir un hôte valide

SELECT
    l.id AS listing_id,
    l.host_id
FROM {{ ref('silver_listings') }} l
LEFT JOIN {{ ref('silver_hosts') }} h ON l.host_id = h.id
WHERE h.id IS NULL