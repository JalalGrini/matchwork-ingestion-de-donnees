import pandas as pd
import psycopg2
import os
import hashlib
from datetime import datetime

import os

# --- CONFIGURATION BASE DE DONNÉES ---
# Host logic: 
# 1. Use environment variable if provided
# 2. If inside Docker reaching Windows Host: "host.docker.internal"
# 3. If running script directly on Windows: "localhost"
DB_HOST = os.environ.get("DB_HOST", "100.93.96.82")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "job_intelligent_dw")
DB_USER = os.environ.get("DB_USER", "airflow")
DB_PASS = os.environ.get("DB_PASS", "airflow")



def execute_sql_file(conn, filename):
    """
    Lit un fichier .sql et exécute son contenu dans PostgreSQL.
    C'est ici que l'intégration se fait !
    """
    if not os.path.exists(filename):
        print(
            f"⚠️ Fichier {filename} introuvable. Assurez-vous qu'il est dans le même dossier.")
        return False

    print(f"🏗️ Exécution du script DDL : {filename}...")
    cursor = conn.cursor()
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            sql_script = file.read()
            cursor.execute(sql_script)
            conn.commit()
            print("✅ Schéma validé/créé avec succès.")
            return True
    except Exception as e:
        print(f"❌ Erreur lors de l'exécution du fichier SQL : {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()


def process_dim_date(cursor, date_obj):
    """Peuple la table dim_date et retourne l'ID (Section 4.5 du PDF)"""
    if date_obj is None or pd.isna(date_obj):
        return None

    # 1. Si c'est une chaîne de caractères, on la convertit en datetime
    if isinstance(date_obj, str):
        try:
            date_obj = datetime.strptime(date_obj, "%Y-%m-%d")
        except ValueError:
            return None

    # 2. Extraction sécurisée de l'objet date pur (gère datetime et date)
    pure_date = date_obj.date() if hasattr(date_obj, 'date') else date_obj

    # 3. Calcul des attributs temporels
    date_id = int(pure_date.strftime("%Y%m%d"))
    day_of_week = pure_date.weekday() + 1
    is_weekend = day_of_week in [6, 7]

    cursor.execute('''
        INSERT INTO dim_date (date_id, full_date, year, month, day, quarter, week, day_of_week, day_of_week_name, is_weekend)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (date_id) DO NOTHING
    ''', (
        date_id, pure_date, pure_date.year, pure_date.month, pure_date.day,
        (pure_date.month - 1) // 3 + 1, pure_date.isocalendar()[1],
        day_of_week, pure_date.strftime("%A")[:10], is_weekend
    ))
    return date_id


def process_silver_to_gold(date_execution=None):
    """
    Lit les données Silver (Parquet) et alimente le Data Warehouse (PostgreSQL).
    """
    if date_execution is None:
        date_execution = datetime.now().strftime("%Y-%m-%d")

    silver_filepath = f"data_lake/silver/{date_execution}/jobs_cleaned.parquet"

    if not os.path.exists(silver_filepath):
        print(f"❌ Aucune donnée Silver trouvée à {silver_filepath}.")
        return

    print(f"📖 Chargement des données Processed/Silver : {silver_filepath}")
    try:
        df_silver = pd.read_parquet(silver_filepath)
    except Exception as e:
        print(f"❌ Erreur lors de la lecture du fichier Parquet: {e}")
        print(f"   ℹ️  Le fichier {silver_filepath} semble corrompu.")
        print(f"   📝 Solution: Régénérez les données Silver en exécutant: python silver_layer.py")
        return

    if df_silver.empty:
        print(f"⚠️ Aucune donnée dans le fichier Silver.")
        return

    try:
        conn = psycopg2.connect(
            host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS, port=DB_PORT)

        # --- INTÉGRATION DU FICHIER SQL ---
        # On appelle le fichier .sql avant toute insertion pour garantir que les tables existent
        sql_file_path = "schema_gold.sql"
        if not execute_sql_file(conn, sql_file_path):
            print("Arrêt du processus suite à une erreur DDL.")
            conn.close()
            return

        cursor = conn.cursor()
    except Exception as e:
        print(f"❌ Erreur connexion PostgreSQL : {e}")
        print(f"\n📋 Configuration utilisée:")
        print(f"   - Host: {DB_HOST}")
        print(f"   - Port: {DB_PORT}")
        print(f"   - Database: {DB_NAME}")
        print(f"   - User: {DB_USER}")
        print(f"\n💡 Solutions possibles:")
        print(
            f"   1. Vérifiez que PostgreSQL est en cours d'exécution sur {DB_HOST}:{DB_PORT}")
        print(f"   2. Modifiez la connexion via des variables d'environnement:")
        print(f"      set DB_HOST=localhost")
        print(f"      set DB_PORT=5432")
        return

    offres_inserees, offres_ignorees = 0, 0
    today_date = datetime.now().date()

    print("🔄 Début de l'intégration des données dans les dimensions et faits...")

    for index, row in df_silver.iterrows():
        # --- 1. GESTION DES DATES ---
        date_posted_id = process_dim_date(
            cursor, row.get('date_posted', today_date))
        date_scraped_id = process_dim_date(
            cursor, row.get('date_scraped', today_date))

        # --- 2. GESTION SOURCE ---
        source_name = row.get('source', 'Anapec').title()
        cursor.execute(
            "INSERT INTO dim_source (source_name) VALUES (%s) ON CONFLICT (source_name) DO UPDATE SET source_name=EXCLUDED.source_name RETURNING source_id", (source_name,))
        source_id = cursor.fetchone()[0]

        # --- 3. GESTION LOCALISATION ---
        # --- 3. GESTION LOCALISATION ---
        # Safe fallback: if it's missing (NaN) or empty, use 'Inconnu'
        raw_city = row.get('city', row.get('location', 'Inconnu'))
        if pd.isna(raw_city) or not str(raw_city).strip():
            city_name = 'Inconnu'
        else:
            city_name = str(raw_city).strip().title()
        cursor.execute("INSERT INTO dim_location (city_name, country) VALUES (%s, 'Maroc') ON CONFLICT (city_name) DO UPDATE SET city_name=EXCLUDED.city_name RETURNING location_id", (city_name,))
        location_id = cursor.fetchone()[0]

        # --- 4. GESTION ENTREPRISE ---
        company_name = str(row.get('company', 'Confidentiel')).strip().title()
        cursor.execute("INSERT INTO dim_company (company_name, valid_from_date, is_current) VALUES (%s, %s, TRUE) ON CONFLICT (company_name) DO UPDATE SET company_name=EXCLUDED.company_name RETURNING company_id", (company_name, today_date))
        company_id = cursor.fetchone()[0]

        # --- 5. GESTION JOB ---
        job_title = str(row.get('title', row.get(
            'job_title', 'Titre Inconnu'))).strip()
        job_desc = str(row.get('description', row.get('job_description', '')))

        job_hash_input = f"{job_title}{job_desc[:100]}".encode('utf-8')
        job_hash = hashlib.md5(job_hash_input).hexdigest()

        cursor.execute('''
            INSERT INTO dim_jobs (job_hash, job_title, job_description, valid_from_date, is_current)
            VALUES (%s, %s, %s, %s, TRUE)
            ON CONFLICT (job_hash) DO UPDATE SET job_title=EXCLUDED.job_title
            RETURNING job_id
        ''', (job_hash, job_title, job_desc, today_date))
        job_id = cursor.fetchone()[0]

        # --- 6. GESTION FAITS ---
        job_link = row.get('job_url', row.get('job_link', f'no_url_{index}'))

        dedup_str = f"{job_title}{company_name}{city_name}{source_name}{job_link}".encode(
            'utf-8')
        dedup_key = hashlib.md5(dedup_str).hexdigest()

        cursor.execute('''
            INSERT INTO fact_job_postings 
            (dedup_key, job_id, company_id, location_id, source_id, date_posted_id, date_scraped_id, job_link, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, TRUE)
            ON CONFLICT (dedup_key) DO NOTHING
            RETURNING posting_id
        ''', (dedup_key, job_id, company_id, location_id, source_id, date_posted_id, date_scraped_id, job_link))

        result = cursor.fetchone()

        if result:
            offres_inserees += 1
            posting_id = result[0]

            # --- 7. GESTION COMPÉTENCES ---
            skills = row.get('skills', row.get('competences_requises', []))
            if isinstance(skills, str):
                skills = skills.split(', ')

            for skill in skills:
                if not skill:
                    continue
                cursor.execute(
                    "INSERT INTO dim_skill (skill_name) VALUES (%s) ON CONFLICT (skill_name) DO UPDATE SET skill_name=EXCLUDED.skill_name RETURNING skill_id", (skill.strip().title(),))
                skill_id = cursor.fetchone()[0]
                cursor.execute(
                    "INSERT INTO bridge_fact_skill (posting_id, skill_id) VALUES (%s, %s) ON CONFLICT (posting_id, skill_id) DO NOTHING", (posting_id, skill_id))
        else:
            offres_ignorees += 1

    conn.commit()
    cursor.close()
    conn.close()

    print(f"✨ Chargement Gold terminé avec succès !")
    print(f"   - Annonces insérées : {offres_inserees}")
    print(f"   - Doublons ignorés : {offres_ignorees}")


if __name__ == "__main__":
    process_silver_to_gold()
