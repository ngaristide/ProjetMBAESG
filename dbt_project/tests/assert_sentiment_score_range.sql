-- tests/assert_sentiment_score_range.sql
-- Test personnalisé : le score de sentiment doit être dans [-1, 1]

SELECT
    listing_id,
    review_date,
    sentiment,
    sentiment_score
FROM {{ ref('silver_reviews') }}
WHERE sentiment_score NOT IN (-1, 0, 1)
   OR sentiment_score IS NULL