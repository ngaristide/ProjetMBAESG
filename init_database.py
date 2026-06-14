"""
init_database.py
Script d'initialisation de la base DuckDB
"""

import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH  = DATA_DIR / "airbnb.duckdb"

def get_connection():
    DATA_DIR.mkdir(exist_ok=True)
    return duckdb.connect(str(DB_PATH))

def create_schemas(con):
    for schema in ["bronze", "silver", "gold", "seeds"]:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    print("✅ Schémas créés")

def load_bronze(con):
    con.execute("""
        CREATE OR REPLACE TABLE seeds.seed_full_moon_dates AS
        SELECT CAST(full_moon_date AS DATE) AS full_moon_date,
               current_timestamp AS ingested_at
        FROM read_csv_auto(?)
    """, [str(DATA_DIR / "seed_full_moon_dates.csv")])

    con.execute("""
        CREATE OR REPLACE VIEW bronze.bronze_listings AS
        SELECT CAST(id AS INTEGER) AS id,
               CAST(listing_url AS VARCHAR) AS listing_url,
               CAST(name AS VARCHAR) AS name,
               CAST(room_type AS VARCHAR) AS room_type,
               CAST(minimum_nights AS INTEGER) AS minimum_nights,
               CAST(host_id AS INTEGER) AS host_id,
               CAST(price AS VARCHAR) AS price,
               CAST(created_at AS TIMESTAMP) AS created_at,
               CAST(updated_at AS TIMESTAMP) AS updated_at,
               current_timestamp AS ingested_at
        FROM read_json_auto(?)
    """, [str(DATA_DIR / "listings.json")])

    con.execute("""
        CREATE OR REPLACE VIEW bronze.bronze_hosts AS
        SELECT CAST(id AS INTEGER) AS id,
               CAST(name AS VARCHAR) AS name,
               CAST(host_is_superhost AS INTEGER) AS host_is_superhost,
               CAST(created_at AS TIMESTAMP) AS created_at,
               CAST(updated_at AS TIMESTAMP) AS updated_at,
               current_timestamp AS ingested_at
        FROM read_csv_auto(?)
    """, [str(DATA_DIR / "hosts.csv")])

    con.execute("""
        CREATE OR REPLACE VIEW bronze.bronze_reviews AS
        SELECT CAST(listing_id AS INTEGER) AS listing_id,
               CAST(date AS DATE) AS review_date,
               CAST(reviewer_name AS VARCHAR) AS reviewer_name,
               CAST(comments AS VARCHAR) AS comments,
               CAST(sentiment AS VARCHAR) AS sentiment,
               current_timestamp AS ingested_at
        FROM read_csv_auto(?)
    """, [str(DATA_DIR / "reviews.csv")])

    print("✅ Couche Bronze chargée")

def load_silver(con):
    con.execute("""
        CREATE OR REPLACE TABLE silver.silver_listings AS
        WITH cleaned AS (
            SELECT id, listing_url, TRIM(name) AS name, room_type,
                   CASE WHEN minimum_nights <= 0 THEN 1 ELSE minimum_nights END AS minimum_nights,
                   host_id,
                   CAST(REGEXP_REPLACE(price, '[^\\d.]', '') AS FLOAT) AS price_usd,
                   price AS price_raw, created_at, updated_at, ingested_at,
                   CASE WHEN id IS NULL THEN FALSE
                        WHEN name IS NULL OR TRIM(name) = '' THEN FALSE
                        WHEN host_id IS NULL THEN FALSE
                        WHEN price IS NULL THEN FALSE
                        ELSE TRUE END AS is_valid
            FROM bronze.bronze_listings
        )
        SELECT id, listing_url, name, room_type, minimum_nights, host_id,
               price_usd, price_raw, created_at, updated_at, ingested_at, is_valid,
               CASE WHEN price_usd < 50  THEN 'Budget'
                    WHEN price_usd < 100 THEN 'Economy'
                    WHEN price_usd < 200 THEN 'Standard'
                    WHEN price_usd < 350 THEN 'Premium'
                    ELSE 'Luxury' END AS price_category,
               DATEDIFF('day', created_at::DATE, CURRENT_DATE) AS listing_age_days
        FROM cleaned WHERE is_valid = TRUE
    """)

    con.execute("""
        CREATE OR REPLACE TABLE silver.silver_hosts AS
        SELECT id, TRIM(name) AS name,
               CASE WHEN host_is_superhost = 1 THEN TRUE ELSE FALSE END AS is_superhost,
               created_at, updated_at, ingested_at,
               DATEDIFF('day', created_at::DATE, CURRENT_DATE) AS host_seniority_days,
               CASE WHEN DATEDIFF('day', created_at::DATE, CURRENT_DATE) < 365  THEN 'Nouveau (< 1 an)'
                    WHEN DATEDIFF('day', created_at::DATE, CURRENT_DATE) < 730  THEN 'Intermédiaire (1-2 ans)'
                    WHEN DATEDIFF('day', created_at::DATE, CURRENT_DATE) < 1825 THEN 'Expérimenté (2-5 ans)'
                    ELSE 'Vétéran (5+ ans)' END AS seniority_category
        FROM bronze.bronze_hosts
        WHERE id IS NOT NULL AND name IS NOT NULL
    """)

    con.execute("""
        CREATE OR REPLACE TABLE silver.silver_reviews AS
        SELECT r.listing_id, r.review_date, r.reviewer_name,
               TRIM(r.comments) AS comments,
               LOWER(TRIM(r.sentiment)) AS sentiment,
               r.ingested_at,
               EXTRACT(YEAR  FROM r.review_date)::INTEGER AS review_year,
               EXTRACT(MONTH FROM r.review_date)::INTEGER AS review_month,
               EXTRACT(DOW   FROM r.review_date)::INTEGER AS review_day_of_week,
               STRFTIME(r.review_date, '%B') AS review_month_name,
               CASE r.sentiment
                   WHEN 'positive' THEN  1
                   WHEN 'neutral'  THEN  0
                   WHEN 'negative' THEN -1
                   ELSE 0 END AS sentiment_score,
               LENGTH(TRIM(r.comments)) AS comment_length,
               CASE WHEN EXISTS (
                   SELECT 1 FROM seeds.seed_full_moon_dates fm
                   WHERE ABS(DATEDIFF('day', r.review_date, fm.full_moon_date)) <= 3
               ) THEN TRUE ELSE FALSE END AS is_near_full_moon,
               (SELECT MIN(ABS(DATEDIFF('day', r.review_date, fm.full_moon_date)))
                FROM seeds.seed_full_moon_dates fm) AS days_to_nearest_full_moon
        FROM bronze.bronze_reviews r
        WHERE r.listing_id IS NOT NULL
          AND r.review_date IS NOT NULL
          AND r.sentiment IS NOT NULL
    """)

    print("✅ Couche Silver chargée")

def load_gold(con):
    con.execute("""
        CREATE OR REPLACE TABLE gold.gold_listings_analytics AS
        WITH review_stats AS (
            SELECT listing_id, COUNT(*) AS total_reviews,
                   AVG(sentiment_score) AS avg_sentiment_score,
                   SUM(CASE WHEN sentiment='positive' THEN 1 ELSE 0 END) AS positive_reviews,
                   SUM(CASE WHEN sentiment='neutral'  THEN 1 ELSE 0 END) AS neutral_reviews,
                   SUM(CASE WHEN sentiment='negative' THEN 1 ELSE 0 END) AS negative_reviews,
                   ROUND(100.0*SUM(CASE WHEN sentiment='positive' THEN 1 ELSE 0 END)/COUNT(*),1) AS positive_rate_pct,
                   MIN(review_date) AS first_review_date,
                   MAX(review_date) AS last_review_date
            FROM silver.silver_reviews GROUP BY listing_id
        )
        SELECT l.id AS listing_id, l.name AS listing_name, l.room_type,
               l.price_usd, l.price_category, l.minimum_nights, l.listing_age_days, l.host_id,
               COALESCE(rs.total_reviews,0) AS total_reviews,
               COALESCE(rs.avg_sentiment_score,0) AS avg_sentiment_score,
               COALESCE(rs.positive_reviews,0) AS positive_reviews,
               COALESCE(rs.neutral_reviews,0) AS neutral_reviews,
               COALESCE(rs.negative_reviews,0) AS negative_reviews,
               COALESCE(rs.positive_rate_pct,0) AS positive_rate_pct,
               rs.first_review_date, rs.last_review_date,
               ROUND((COALESCE(rs.avg_sentiment_score,0)*50)+LEAST(COALESCE(rs.total_reviews,0)*5,50),1) AS performance_score
        FROM silver.silver_listings l
        LEFT JOIN review_stats rs ON l.id = rs.listing_id
    """)

    con.execute("""
        CREATE OR REPLACE TABLE gold.gold_hosts_analytics AS
        WITH host_listings AS (
            SELECT host_id, COUNT(*) AS nb_listings,
                   AVG(price_usd) AS avg_price_usd,
                   MIN(price_usd) AS min_price_usd,
                   MAX(price_usd) AS max_price_usd,
                   SUM(CASE WHEN room_type='Entire home/apt' THEN 1 ELSE 0 END) AS nb_entire_homes,
                   SUM(CASE WHEN room_type='Private room'    THEN 1 ELSE 0 END) AS nb_private_rooms,
                   SUM(CASE WHEN room_type='Shared room'     THEN 1 ELSE 0 END) AS nb_shared_rooms
            FROM silver.silver_listings GROUP BY host_id
        ),
        host_reviews AS (
            SELECT l.host_id, COUNT(r.listing_id) AS total_reviews,
                   AVG(r.sentiment_score) AS avg_sentiment_score,
                   ROUND(100.0*SUM(CASE WHEN r.sentiment='positive' THEN 1 ELSE 0 END)/NULLIF(COUNT(*),0),1) AS positive_rate_pct
            FROM silver.silver_reviews r
            JOIN silver.silver_listings l ON r.listing_id = l.id
            GROUP BY l.host_id
        )
        SELECT h.id AS host_id, h.name AS host_name, h.is_superhost,
               h.host_seniority_days, h.seniority_category,
               COALESCE(hl.nb_listings,0) AS nb_listings,
               COALESCE(hl.avg_price_usd,0) AS avg_price_usd,
               COALESCE(hl.min_price_usd,0) AS min_price_usd,
               COALESCE(hl.max_price_usd,0) AS max_price_usd,
               COALESCE(hl.nb_entire_homes,0) AS nb_entire_homes,
               COALESCE(hl.nb_private_rooms,0) AS nb_private_rooms,
               COALESCE(hl.nb_shared_rooms,0) AS nb_shared_rooms,
               COALESCE(hr.total_reviews,0) AS total_reviews,
               COALESCE(hr.avg_sentiment_score,0) AS avg_sentiment_score,
               COALESCE(hr.positive_rate_pct,0) AS positive_rate_pct,
               ROUND(COALESCE(hl.avg_price_usd,0)*COALESCE(hl.nb_listings,0),2) AS estimated_daily_revenue
        FROM silver.silver_hosts h
        LEFT JOIN host_listings hl ON h.id = hl.host_id
        LEFT JOIN host_reviews hr ON h.id = hr.host_id
    """)

    con.execute("""
        CREATE OR REPLACE TABLE gold.gold_full_moon_impact AS
        WITH global_stats AS (
            SELECT AVG(sentiment_score) AS global_avg, COUNT(*) AS total
            FROM silver.silver_reviews
        ),
        moon_stats AS (
            SELECT is_near_full_moon, COUNT(*) AS nb_reviews,
                   AVG(sentiment_score) AS avg_sentiment,
                   ROUND(100.0*SUM(CASE WHEN sentiment='positive' THEN 1 ELSE 0 END)/COUNT(*),1) AS positive_pct,
                   ROUND(100.0*SUM(CASE WHEN sentiment='negative' THEN 1 ELSE 0 END)/COUNT(*),1) AS negative_pct,
                   ROUND(100.0*SUM(CASE WHEN sentiment='neutral'  THEN 1 ELSE 0 END)/COUNT(*),1) AS neutral_pct,
                   AVG(comment_length) AS avg_comment_length
            FROM silver.silver_reviews GROUP BY is_near_full_moon
        )
        SELECT ms.is_near_full_moon,
               CASE WHEN ms.is_near_full_moon THEN 'Période pleine lune (±3j)' ELSE 'Hors pleine lune' END AS period_label,
               ms.nb_reviews, ROUND(ms.avg_sentiment,3) AS avg_sentiment,
               ms.positive_pct, ms.negative_pct, ms.neutral_pct,
               ROUND(ms.avg_comment_length,1) AS avg_comment_length,
               ROUND(gs.global_avg,3) AS global_avg_sentiment,
               ROUND(ms.avg_sentiment-gs.global_avg,3) AS sentiment_vs_global,
               ROUND(100.0*ms.nb_reviews/gs.total,1) AS pct_of_total_reviews
        FROM moon_stats ms CROSS JOIN global_stats gs
        ORDER BY ms.is_near_full_moon DESC
    """)

    con.execute("""
        CREATE OR REPLACE TABLE gold.gold_reviews_analytics AS
        SELECT review_year, review_month, review_month_name,
               COUNT(*) AS nb_reviews,
               ROUND(AVG(sentiment_score),3) AS avg_sentiment,
               ROUND(100.0*SUM(CASE WHEN sentiment='positive' THEN 1 ELSE 0 END)/COUNT(*),1) AS positive_pct,
               ROUND(100.0*SUM(CASE WHEN sentiment='negative' THEN 1 ELSE 0 END)/COUNT(*),1) AS negative_pct,
               SUM(CASE WHEN is_near_full_moon THEN 1 ELSE 0 END) AS moon_period_reviews,
               ROUND(100.0*SUM(CASE WHEN is_near_full_moon THEN 1 ELSE 0 END)/COUNT(*),1) AS moon_period_pct
        FROM silver.silver_reviews
        GROUP BY review_year, review_month, review_month_name
        ORDER BY review_year, review_month
    """)

    print("✅ Couche Gold chargée")

def print_summary(con):
    print("\n📊 Résumé :")
    tables = [
        ("Logements (Silver)",  "SELECT COUNT(*) FROM silver.silver_listings"),
        ("Hôtes (Silver)",      "SELECT COUNT(*) FROM silver.silver_hosts"),
        ("Avis (Silver)",       "SELECT COUNT(*) FROM silver.silver_reviews"),
        ("Dates pleine lune",   "SELECT COUNT(*) FROM seeds.seed_full_moon_dates"),
    ]
    for label, sql in tables:
        count = con.execute(sql).fetchone()[0]
        print(f"  • {label:<30} {count:>5} enregistrements")

if __name__ == "__main__":
    print("🚀 Initialisation de la base DuckDB...")
    con = get_connection()
    try:
        create_schemas(con)
        load_bronze(con)
        load_silver(con)
        load_gold(con)
        print_summary(con)
        print(f"\n✅ Base créée : {DB_PATH}")
    finally:
        con.close()