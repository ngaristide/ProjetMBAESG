-- macros/data_quality.sql
-- Macros utilitaires pour la qualité des données

{% macro count_nulls(model, column_name) %}
    SELECT COUNT(*) AS null_count
    FROM {{ model }}
    WHERE {{ column_name }} IS NULL
{% endmacro %}

{% macro validate_date_range(column_name, min_date, max_date) %}
    {{ column_name }} BETWEEN '{{ min_date }}' AND '{{ max_date }}'
{% endmacro %}

{% macro sentiment_label(score_column) %}
    CASE
        WHEN {{ score_column }} > 0  THEN 'positive'
        WHEN {{ score_column }} < 0  THEN 'negative'
        ELSE 'neutral'
    END
{% endmacro %}

{% macro price_category(price_column) %}
    CASE
        WHEN {{ price_column }} < 50  THEN 'Budget'
        WHEN {{ price_column }} < 100 THEN 'Economy'
        WHEN {{ price_column }} < 200 THEN 'Standard'
        WHEN {{ price_column }} < 350 THEN 'Premium'
        ELSE 'Luxury'
    END
{% endmacro %}