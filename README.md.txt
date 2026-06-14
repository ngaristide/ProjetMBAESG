# Airbnb Analytics Platform
**MBAESG - Management Opérationnel 2026**
**Auteur : Aristide NGOUALEM**

## Présentation
Plateforme analytique Airbnb construite avec DuckDB, dbt et Streamlit.
Elle permet d'analyser les logements, les hôtes, les avis clients
et l'impact des nuits de pleine lune sur les évaluations.

## Installation

1. Cloner le dépôt :
git clone https://github.com/ngaristide/ProjetMBAESG.git
cd ProjetMBAESG

2. Installer les dépendances :
pip install -r requirements.txt

3. Initialiser la base DuckDB :
python init_database.py

4. Lancer le dashboard :
streamlit run streamlit_app/app.py

## Fonctionnalités
- Analyse logements : prix, types, performance
- Analyse hôtes : superhosts, ancienneté, revenus
- Analyse avis : sentiment, évolution mensuelle
- Impact pleine lune : comparaison sentiment ±3 jours
- Filtres dynamiques : type, prix, statut hôte, année

## Architecture
Données brutes (CSV/JSON) → Bronze → Silver → Gold → Streamlit

## Répartition des tâches
Aristide NGOUALEM : ensemble du projet