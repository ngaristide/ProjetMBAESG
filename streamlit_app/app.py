"""
streamlit_app/app.py
Application Streamlit - Airbnb Analytics Platform
Dashboard interactif connecté à DuckDB
"""

import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

st.set_page_config(
    page_title="Airbnb Analytics Platform",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .hero-header {
        background: linear-gradient(135deg, #FF385C 0%, #BD1E59 100%);
        color: white;
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 20px rgba(255,56,92,0.25);
    }
    .hero-header h1 { margin: 0; font-size: 2.2rem; font-weight: 700; }
    .hero-header p  { margin: 0.4rem 0 0; opacity: 0.88; font-size: 1rem; }
    .kpi-card {
        background: white;
        border: 1px solid #EBEBEB;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    .kpi-value { font-size: 2rem; font-weight: 700; color: #FF385C; }
    .kpi-label { font-size: 0.82rem; color: #717171; margin-top: 4px; text-transform: uppercase; }
    .section-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #222222;
        border-left: 4px solid #FF385C;
        padding-left: 0.75rem;
        margin: 1.5rem 0 1rem;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_db_connection():
    base_dir = Path(__file__).parent.parent
    db_path = base_dir / "data" / "airbnb.duckdb"
    if not db_path.exists():
        st.error("Base de données introuvable. Lancez d'abord python init_database.py")
        st.stop()
    return duckdb.connect(str(db_path), read_only=False)

@st.cache_data(ttl=300)
def query(_con, sql):
    return _con.execute(sql).df()

con = get_db_connection()

st.markdown("""
<div class="hero-header">
    <h1>🏠 Airbnb Analytics Platform</h1>
    <p>Plateforme d'analyse des logements, hôtes et avis clients · Propulsée par DuckDB</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 🔧 Filtres")
    room_types = query(con, "SELECT DISTINCT room_type FROM silver.silver_listings ORDER BY room_type")["room_type"].tolist()
    selected_room_types = st.multiselect("Type de logement", room_types, default=room_types)
    price_range = query(con, "SELECT MIN(price_usd)::INT AS mn, MAX(price_usd)::INT AS mx FROM silver.silver_listings").iloc[0]
    price_min, price_max = st.slider("Prix par nuit (USD)", int(price_range["mn"]), int(price_range["mx"]), (int(price_range["mn"]), int(price_range["mx"])))
    superhost_filter = st.radio("Hôtes", ["Tous", "Superhosts uniquement", "Hôtes réguliers"])
    st.markdown("---")
    years = query(con, "SELECT DISTINCT review_year FROM gold.gold_reviews_analytics ORDER BY review_year")["review_year"].tolist()
    selected_years = st.multiselect("Années", years, default=years)

room_filter = "', '".join(selected_room_types) if selected_room_types else "''"
year_filter = ", ".join(str(y) for y in selected_years) if selected_years else "0"
superhost_sql = ""
if superhost_filter == "Superhosts uniquement":
    superhost_sql = "AND h.is_superhost = TRUE"
elif superhost_filter == "Hôtes réguliers":
    superhost_sql = "AND h.is_superhost = FALSE"

kpi_df = query(con, f"""
    SELECT
        COUNT(DISTINCT l.listing_id)                            AS nb_listings,
        COUNT(DISTINCT l.host_id)                               AS nb_hosts,
        SUM(l.total_reviews)                                    AS total_reviews,
        ROUND(AVG(l.price_usd), 0)                             AS avg_price,
        ROUND(AVG(l.positive_rate_pct), 1)                     AS avg_positive_pct,
        COUNT(DISTINCT CASE WHEN h.is_superhost THEN l.host_id END) AS nb_superhosts
    FROM gold.gold_listings_analytics l
    JOIN silver.silver_hosts h ON l.host_id = h.id
    WHERE l.room_type IN ('{room_filter}')
      AND l.price_usd BETWEEN {price_min} AND {price_max}
      {superhost_sql}
""")
kpi = kpi_df.iloc[0]

cols = st.columns(6)
kpis = [
    (int(kpi["nb_listings"]), "Logements"),
    (int(kpi["nb_hosts"]), "Hôtes"),
    (int(kpi["total_reviews"]), "Avis clients"),
    (f"${int(kpi['avg_price'])}", "Prix moyen / nuit"),
    (f"{kpi['avg_positive_pct']}%", "Taux positif"),
    (int(kpi["nb_superhosts"]), "Superhosts"),
]
for col, (val, label) in zip(cols, kpis):
    with col:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-value">{val}</div>
            <div class="kpi-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "🏘️ Logements", "👤 Hôtes", "⭐ Avis", "🌕 Pleine Lune"
])

with tab1:
    st.markdown('<div class="section-title">Distribution des logements</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        df_room = query(con, f"""
            SELECT room_type, COUNT(*) AS nb
            FROM gold.gold_listings_analytics
            WHERE room_type IN ('{room_filter}')
              AND price_usd BETWEEN {price_min} AND {price_max}
            GROUP BY room_type
        """)
        fig = px.pie(df_room, values="nb", names="room_type",
                     title="Répartition par type de logement",
                     color_discrete_sequence=["#FF385C","#FF7089","#FFB3C1","#BD1E59"],
                     hole=0.4)
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        df_price_cat = query(con, f"""
            SELECT price_category, COUNT(*) AS nb
            FROM gold.gold_listings_analytics
            WHERE room_type IN ('{room_filter}')
              AND price_usd BETWEEN {price_min} AND {price_max}
            GROUP BY price_category
            ORDER BY CASE price_category
                WHEN 'Budget' THEN 1 WHEN 'Economy' THEN 2
                WHEN 'Standard' THEN 3 WHEN 'Premium' THEN 4
                WHEN 'Luxury' THEN 5 END
        """)
        fig2 = px.bar(df_price_cat, x="price_category", y="nb",
                      title="Catégories de prix",
                      color="nb", color_continuous_scale=["#FFD6DC","#FF385C"],
                      text="nb")
        fig2.update_layout(height=350, coloraxis_showscale=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">Performance des logements</div>', unsafe_allow_html=True)
    df_perf = query(con, f"""
        SELECT listing_name, price_usd, total_reviews, positive_rate_pct,
               performance_score, room_type
        FROM gold.gold_listings_analytics
        WHERE room_type IN ('{room_filter}')
          AND price_usd BETWEEN {price_min} AND {price_max}
        ORDER BY performance_score DESC
    """)
    fig3 = px.scatter(df_perf, x="price_usd", y="positive_rate_pct",
                      size="total_reviews", color="room_type",
                      hover_name="listing_name",
                      title="Prix vs Taux de satisfaction",
                      color_discrete_sequence=["#FF385C","#FF7089","#FFB3C1","#BD1E59"],
                      size_max=40)
    fig3.update_layout(height=420)
    st.plotly_chart(fig3, use_container_width=True)

with tab2:
    st.markdown('<div class="section-title">Profils des hôtes</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        df_sh = query(con, f"""
            SELECT CASE WHEN is_superhost THEN 'Superhost ⭐' ELSE 'Hôte régulier' END AS type,
                   COUNT(*) AS nb,
                   ROUND(AVG(avg_price_usd), 0) AS avg_price,
                   ROUND(AVG(positive_rate_pct), 1) AS avg_satisfaction
            FROM gold.gold_hosts_analytics
            GROUP BY is_superhost
        """)
        fig_sh = px.bar(df_sh, x="type", y=["avg_price","avg_satisfaction"],
                        barmode="group", title="Superhost vs Régulier",
                        color_discrete_map={"avg_price":"#FF385C","avg_satisfaction":"#222222"})
        fig_sh.update_layout(height=380)
        st.plotly_chart(fig_sh, use_container_width=True)
    with col2:
        df_sen = query(con, """
            SELECT seniority_category, COUNT(*) AS nb
            FROM gold.gold_hosts_analytics
            GROUP BY seniority_category
        """)
        fig_sen = px.pie(df_sen, values="nb", names="seniority_category",
                         title="Répartition par ancienneté",
                         color_discrete_sequence=["#FF385C","#FF7089","#FFB3C1","#BD1E59"],
                         hole=0.35)
        fig_sen.update_layout(height=380)
        st.plotly_chart(fig_sen, use_container_width=True)

with tab3:
    st.markdown('<div class="section-title">Évolution des avis</div>', unsafe_allow_html=True)
    df_monthly = query(con, f"""
        SELECT * FROM gold.gold_reviews_analytics
        WHERE review_year IN ({year_filter})
        ORDER BY review_year, review_month
    """)
    if not df_monthly.empty:
        df_monthly["period"] = df_monthly["review_year"].astype(str) + "-" + df_monthly["review_month"].astype(str).str.zfill(2)
        fig_m = make_subplots(rows=2, cols=1, shared_xaxes=True,
                              subplot_titles=("Nombre d'avis", "Taux positifs (%)"))
        fig_m.add_trace(go.Bar(x=df_monthly["period"], y=df_monthly["nb_reviews"],
                               name="Avis", marker_color="#FF385C"), row=1, col=1)
        fig_m.add_trace(go.Scatter(x=df_monthly["period"], y=df_monthly["positive_pct"],
                                   mode="lines+markers", name="% positifs",
                                   line=dict(color="#222222", width=2)), row=2, col=1)
        fig_m.update_layout(height=480)
        st.plotly_chart(fig_m, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        df_sent = query(con, f"""
            SELECT sentiment, COUNT(*) AS nb
            FROM silver.silver_reviews r
            JOIN silver.silver_listings l ON r.listing_id = l.id
            WHERE l.room_type IN ('{room_filter}')
            GROUP BY sentiment
        """)
        fig_sent = px.pie(df_sent, values="nb", names="sentiment",
                          title="Distribution des sentiments",
                          color="sentiment",
                          color_discrete_map={"positive":"#22C55E","neutral":"#EAB308","negative":"#EF4444"},
                          hole=0.4)
        fig_sent.update_layout(height=350)
        st.plotly_chart(fig_sent, use_container_width=True)
    with col2:
        df_sent_type = query(con, f"""
            SELECT l.room_type,
                   ROUND(100.0 * SUM(CASE WHEN r.sentiment='positive' THEN 1 ELSE 0 END)/COUNT(*),1) AS positive_pct,
                   ROUND(100.0 * SUM(CASE WHEN r.sentiment='neutral'  THEN 1 ELSE 0 END)/COUNT(*),1) AS neutral_pct,
                   ROUND(100.0 * SUM(CASE WHEN r.sentiment='negative' THEN 1 ELSE 0 END)/COUNT(*),1) AS negative_pct
            FROM silver.silver_reviews r
            JOIN silver.silver_listings l ON r.listing_id = l.id
            WHERE l.room_type IN ('{room_filter}')
            GROUP BY l.room_type
        """)
        fig_stack = px.bar(df_sent_type, x="room_type",
                           y=["positive_pct","neutral_pct","negative_pct"],
                           title="Sentiment par type de logement", barmode="stack",
                           color_discrete_map={"positive_pct":"#22C55E","neutral_pct":"#EAB308","negative_pct":"#EF4444"})
        fig_stack.update_layout(height=350)
        st.plotly_chart(fig_stack, use_container_width=True)

with tab4:
    st.markdown('<div class="section-title">Impact des nuits de pleine lune</div>', unsafe_allow_html=True)
    df_moon = query(con, "SELECT * FROM gold.gold_full_moon_impact ORDER BY is_near_full_moon DESC")
    if df_moon.shape[0] >= 2:
        moon_row   = df_moon[df_moon["is_near_full_moon"] == True].iloc[0]
        normal_row = df_moon[df_moon["is_near_full_moon"] == False].iloc[0]
        delta_sent = float(moon_row["avg_sentiment"]) - float(normal_row["avg_sentiment"])
        delta_pos  = float(moon_row["positive_pct"])  - float(normal_row["positive_pct"])
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Sentiment pleine lune", f"{moon_row['avg_sentiment']:.3f}", delta=f"{delta_sent:+.3f}")
        with col2:
            st.metric("Sentiment hors lune", f"{normal_row['avg_sentiment']:.3f}")
        with col3:
            st.metric("Taux positif pleine lune", f"{moon_row['positive_pct']}%", delta=f"{delta_pos:+.1f}%")
        with col4:
            st.metric("Avis période lune", int(moon_row["nb_reviews"]))

        col5, col6 = st.columns(2)
        with col5:
            fig_moon = go.Figure()
            for _, row in df_moon.iterrows():
                fig_moon.add_trace(go.Bar(
                    name=row["period_label"],
                    x=["Positifs %","Neutres %","Négatifs %"],
                    y=[row["positive_pct"], row["neutral_pct"], row["negative_pct"]],
                    text=[f"{v:.1f}%" for v in [row["positive_pct"], row["neutral_pct"], row["negative_pct"]]],
                    textposition="auto"
                ))
            fig_moon.update_layout(title="Sentiments : Pleine lune vs Hors lune",
                                   barmode="group", height=400,
                                   colorway=["#FF385C","#222222"])
            st.plotly_chart(fig_moon, use_container_width=True)
        with col6:
            fig_len = go.Figure(go.Bar(
                x=df_moon["period_label"],
                y=df_moon["avg_comment_length"],
                marker_color=["#FF385C","#717171"],
                text=df_moon["avg_comment_length"].apply(lambda x: f"{x:.1f} car."),
                textposition="outside"
            ))
            fig_len.update_layout(title="Longueur moyenne des commentaires", height=400)
            st.plotly_chart(fig_len, use_container_width=True)

        st.info(f"""
        **🔍 Interprétation**
        • Avis en période pleine lune : **{moon_row['pct_of_total_reviews']}%** du total
        • Score sentiment pleine lune : **{moon_row['avg_sentiment']:.3f}** (écart : **{delta_sent:+.3f}**)
        • Longueur moyenne commentaires : **{moon_row['avg_comment_length']:.1f}** car. vs **{normal_row['avg_comment_length']:.1f}** hors lune
        """)

st.markdown("---")
st.markdown("<div style='text-align:center;color:#717171;font-size:0.82rem;'>Airbnb Analytics Platform · Aristide NGOUALEM · MBAESG 2026</div>", unsafe_allow_html=True)