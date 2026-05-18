# 🚀 Job Intelligent - MatchWork: Plateforme Intelligente d'Ingestion & Recommandation d'Emplois

Bienvenue dans le dépôt officiel de **Job Intelligent - MatchWork**, une plateforme d'ingestion de données à haute performance et de recommandation d'offres d'emploi en temps réel, basée sur une architecture de Lakehouse moderne et le paradigme décisionnel du Schéma en Étoile.

Ce projet orchestre un pipeline d'ingestion Medallion (Bronze, Silver, Gold), classifie proprement les compétences et les langues, et offre un portail web moderne (FastAPI + React/TSX) permettant aux candidats de s'authentifier, de compléter leur profil et d'obtenir instantanément des recommandations de postes hautement personnalisées basées sur la **similarité cosinus**.

---

## 📂 Structure Clean du Projet (Job Intelligent - MatchWork)

Voici l'arborescence propre du projet final :

```text
Job Intelligent - MatchWork/
├── dags/                       # Orchestration Apache Airflow
│   └── job_scraper_dag.py      # DAG programmant et enchaînant le scraper, le silver et gold ETL
├── data_lake/                  # Stockage historique brut des fichiers de scraping
├── scripts/                    # Scripts utilitaires d'analyse de données
├── webapp/                     # Répertoire Principal de l'Application Web
│   ├── schema_webapp.sql       # Script de DDL SQL de la WebApp (Users, Recs, Vues Power BI)
│   ├── backend/                # API REST de Haute Performance (FastAPI)
│   │   ├── main.py             # Point d'entrée de l'application REST et montage des assets
│   │   ├── auth.py             # Gestion sécurisée des mots de passe et tokens JWT
│   │   ├── database.py         # Pooling psycopg2 optimisé pour PostgreSQL
│   │   ├── models.py           # Modèles de données typés avec Pydantic
│   │   ├── recommendations.py  # Algorithme mathématique de matching (Similarité Cosinus)
│   │   └── requirements.txt    # Dépendances système et packages Python
│   └── matchwork_frontend/     # Interface utilisateur premium (React/TypeScript + Vite)
│       ├── src/components/     # Composants UX interactifs et modernes
│       │   ├── layout/         # Barre de navigation responsive et dynamique
│       │   └── pages/          # Écrans (Dashboard, Jobs, Recommendations, SavedJobs)
│       └── package.json        # Dépendances et scripts NPM
├── scrap_final.py              # Script principal de scraping (Indeed, Anapec, LinkedIn)
├── scrap_final_filtered.py     # Variante filtrée sémantiquement (IT/IA/Data)
├── silver_layer.py             # Couche Silver : nettoyage et extraction NLP des skills (spaCy)
├── gold_layer.py               # Couche Gold : Transformation et chargement en schéma Étoile
├── schema_gold.sql             # Script DDL SQL de la base Data Warehouse
├── setup_airflow.py            # Outils de déploiement et configuration Airflow
├── fix_airflow.py              # Scripts correcteurs d'environnement
├── categorize_skills.py        # Script de classification Skills techniques vs Langues
└── run_frontend.bat            # Script batch de démarrage rapide
```

---

## 🏗️ Architecture du Pipeline de Données (ETL Medallion)

1. **Couche Bronze (Raw Data Layer)** :
   * Les données issues du scraping multi-portail (`scrap_final_filtered.py`) sont préservées intactes dans la structure chronologique de `data_lake/` sous forme de fichiers bruts.

2. **Couche Silver (Raffinage & spaCy NLP)** :
   * Le script `silver_layer.py` nettoie et valide la donnée, standardise les salaires, normalise les dates, et extrait dynamiquement les compétences et langues à l'aide de modèles linguistiques NLP **spaCy**.

3. **Couche Gold (Data Warehouse en Étoile)** :
   * `gold_layer.py` charge les dimensions (`dim_jobs`, `dim_company`, `dim_location`, `dim_source`) et la table de faits centrale (`fact_job_postings`) dans PostgreSQL, implémentant des mécanismes de **SCD Type 2** (Slowly Changing Dimensions) pour le suivi d'historique.

4. **Classification Propre (IT/AI Skills vs Langues)** :
   * Le script `categorize_skills.py` assure la classification stricte dans la dimension `dim_skill` :
     * **IT/AI** : Compétences technologiques (*Python, SQL, React, Docker, spaCy, etc.*) ➔ Colorées en **bleu** dans l'application.
     * **Language** : Langues humaines (*Anglais, Allemand, Arabe, Français, etc.*) ➔ Colorées en **violet** dans l'application, et dotées de leur propre boîtier de filtre.

---

## 🧠 Algorithme de Recommandation (Similarité Cosinus)

Le matching de profils s'appuie sur une formalisation vectorielle sémantique (Content-Based Filtering). 
Le profil d'un candidat $U$ (compétences et langues) et une offre d'emploi $J$ sont projetés dans un espace multidimensionnel. Le score est calculé par la **Similarité Cosinus** :

$$\text{Similarity}(U, J) = \cos(\theta) = \frac{U \cdot J}{\|U\| \|J\|}$$

Un score proche de **100%** indique une adéquation parfaite des compétences requises, assurant un ciblage idéal.

---

## 📊 Intégration Power BI

Pour faciliter vos analyses de Business Intelligence, la base de données PostgreSQL expose des vues d'analyse analytiques directes :
* **`vw_user_skill_analysis`** : Profil des compétences de vos candidats.
* **`vw_recommendation_metrics`** : Taux d'acceptation et répartition des recommandations générées.
* **`vw_skill_gap_analysis`** : Analyse de l'offre et de la demande (compétences requises par le marché vs compétences possédées par les candidats).

### Mesures DAX recommandées dans Power BI :

* **Nombre Total de Clients** :
  ```dax
  Total Clients = DISTINCTCOUNT(app_users[user_id])
  ```
* **Recommandations Sauvegardées par les Clients** :
  ```dax
  Matches Saved = CALCULATE(COUNT(user_recommendations[recommendation_id]), user_recommendations[is_saved_by_user] = TRUE)
  ```
* **Taux de Conversion des Matchs** :
  ```dax
  Match Conversion Rate = DIVIDE([Matches Saved], COUNT(user_recommendations[recommendation_id]), 0) * 100
  ```

---

## ⚡ Instructions de Démarrage Rapide

### 1. Prérequis Système
Installez les packages Python requis :
```bash
pip install -r webapp/backend/requirements.txt
python -m spacy download fr_core_news_sm
```

### 2. Lancement de l'API Backend (FastAPI)
```bash
cd webapp/backend
python main.py
```
*Le serveur se lance sur `http://localhost:8000`. L'interface de documentation interactive Swagger est accessible sur `http://localhost:8000/docs`.*

### 3. Lancement de l'Application Frontend (React)
Dans un autre terminal :
```bash
cd webapp/matchwork_frontend
npm install
npm run dev
```
*L'application se lance en mode développement sur `http://localhost:5173`. Pour compiler et lier les fichiers de production optimisés dans le backend :*
```bash
npm run build
```

---

## 🔒 Auteurs & Licence
Projet académique développé dans le cadre du module **Data Warehouse & Data Lake (Job Intelligent - MatchWork)**. Tous droits réservés.
