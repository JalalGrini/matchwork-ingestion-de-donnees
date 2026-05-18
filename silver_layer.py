import pandas as pd
import json
import os
import re
from datetime import datetime
import spacy
import sys

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# --- CONFIGURATION ---
try:
    nlp = spacy.load("fr_core_news_md")
except OSError:
    print("Modèle spaCy manquant. Exécutez : python -m spacy download fr_core_news_md")
    exit()

# Dictionnaire de standardisation des titres
TITRES_STANDARDS = {
    "data scientist": ["data scientist", "scientifique des données", "data science"],
    "data engineer": ["data engineer", "ingénieur data", "data engineer aws", "data engineer gcp"],
    "data analyst": ["data analyst", "analyste de données", "analyste data"],
    "développeur": ["développeur", "developpeur", "developer", "programmeur", "ingénieur logiciel", "ingenieur logiciel"],
    "commercial": ["commercial", "commerciale", "vendeur", "vendeuse", "agent commercial"],
    "technicien": ["technicien", "technicienne", "technicien de"],
    "serveur": ["serveur", "serveuse", "employé de restauration", "employe de restauration"],
    "agent de sécurité": ["agent de sécurité", "agent de securite", "agent sécurité", "vigile"],
    "comptable": ["comptable", "agent comptable", "aide comptable"],
    "assistant": ["assistant", "assistante", "secrétaire", "secretaire"],
    "ingénieur": ["ingénieur", "ingenieur", "ingénieure", "ingenieure"],
    "manager": ["manager", "responsable", "chef de", "directeur", "directrice"],
    "ouvrier": ["ouvrier", "ouvrière", "agent de production", "opérateur", "operateur"],
    "employé de ménage": ["employé de ménage", "employe de menage", "agent de ménage", "agent de nettoyage"],
}

# Liste étendue des compétences clés (200+ skills)
SKILLS_DICTIONARY = [
    # Programming Languages
    "python", "sql", "java", "javascript", "typescript", "scala", "r", "php", "c++", "c#", "ruby", "go", "kotlin", "swift", "perl", "rust", "dart", "vba", "matlab", "sas", "cobol",
    # Web Development
    "html", "css", "react", "angular", "vue.js", "vuejs", "node.js", "nodejs", "django", "flask", "spring", "laravel", "symfony", "express", "next.js", "nuxt", "wordpress", "prestashop",
    # Data & Analytics
    "spark", "hadoop", "kafka", "airflow", "dbt", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "matplotlib", "seaborn", "plotly", "dask", "powerbi", "tableau", "looker", "qlik", "excel", "sap", "excel avancé",
    # Machine Learning & AI
    "machine learning", "deep learning", "nlp", "computer vision", "reinforcement learning", "neural networks", "artificial intelligence", "intelligence artificielle", "modélisation", "data mining", "etl",
    # Cloud & DevOps
    "aws", "gcp", "azure", "docker", "kubernetes", "terraform", "jenkins", "git", "linux", "ansible", "ci/cd", "devops", "cloud computing", "serverless", "microservices", "micro-services",
    # Databases
    "mysql", "postgresql", "mongodb", "redis", "oracle", "sql server", "nosql", "elasticsearch", "cassandra", "dynamodb", "snowflake", "bigquery", "mariadb", "sqlite",
    # Networking & Security
    "tcp/ip", "firewall", "vpn", "cybersécurité", "sécurité informatique", "pentest", "iso 27001", "réseaux", "networking", "cisco", "fortinet",
    # Soft Skills & Management
    "communication", "management", "leadership", "travail d'équipe", "esprit d'équipe", "résolution de problèmes", "autonomie", "rigueur", "créativité", "négociation", "gestion de projet", "agile", "scrum", "kanban", "coordination", "planification",
    # Languages
    "anglais", "français", "arabe", "espagnol", "allemand", "italien", "chinois", "portugais", "turc", "russ", "bilingue", "multilingue",
    # Office & Business Tools
    "microsoft office", "word", "powerpoint", "outlook", "teams", "slack", "jira", "confluence", "trello", "notion", "salesforce", "sage",
    # Industry Specific
    "comptabilité", "finance", "comptable", "fiscalité", "audit", "contrôle de gestion", "rh", "ressources humaines", "recrutement", "paie", "logistique", "supply chain", "achat", "procurement", "qualité", "hse", "sécurité", "maintenance", "production", "btp", "génie civil", "électricité", "plomberie", "cuisine", "restauration", "vente", "commerce", "marketing", "digital", "seo", "sem", "google ads", "facebook ads", "community management", "réseaux sociaux", "design", "graphisme", "photoshop", "illustrator", "figma", "adobe", "autocad", "solidworks", "catia",
    # Education & Certifications
    "bac", "baccalauréat", "licence", "master", "doctorat", "ingénieur", "technicien", "bts", "dut", "deug", "cap", "bac pro", "formation continue",
    # Other Technical
    "soudure", "usinage", "cnc", "fraisage", "tournage", "conduite", "permis b", "permis c", "chariot élévateur", "caces", "habilitation électrique", "premiers secours",
]

# Mots à supprimer des titres Anapec (ex: "(10) Commercial" -> "Commercial")
ANAPEC_PREFIX_PATTERN = re.compile(r'^\(\d+\)\s*')

# Villes du Maroc pour normalisation
MAROC_VILLES = {
    "casa": "Casablanca", "casablanca": "Casablanca", "casa-ben msik": "Casablanca", "casa-ain sebaa": "Casablanca",
    "rabat": "Rabat", "agadir": "Agadir", "fes": "Fès", "fes": "Fès", "tangier": "Tanger", "tanger": "Tanger",
    "marrakech": "Marrakech", "marrakesh": "Marrakech", "meknes": "Meknès", "oujda": "Oujda",
    "kenitra": "Kénitra", "kenitra universitaire": "Kénitra", "tetouan": "Tétouan", "saf": "Safi", "safi": "Safi",
    "el jadida": "El Jadida", "essaouira": "Essaouira", "nador": "Nador", "beni mellal": "Beni Mellal",
    "mohammedia": "Mohammedia", "temara": "Témara", "sale": "Salé", "salé": "Salé",
    "settat": "Settat", "berrechid": "Berrechid", "khouribga": "Khouribga", "taza": "Taza",
    "laayoune": "Laâyoune", "dakhla": "Dakhla", "guelmim": "Guelmim", "errachidia": "Errachidia",
    "al hoceima": "Al Hoceima", "ifrane": "Ifrane", "azit": "Azilal", "larache": "Larache",
    "rabat": "Rabat", "skhirat": "Skhirat", "temara": "Témara",
}


def nettoyer_titre_anapec(titre):
    """Supprime les préfixes Anapec comme '(10)' des titres."""
    if not isinstance(titre, str):
        return ""
    titre = ANAPEC_PREFIX_PATTERN.sub("", titre).strip()
    return titre


def normaliser_ville(ville):
    """Normalise les noms de villes."""
    if not isinstance(ville, str) or ville.strip() == "":
        return None
    ville_clean = ville.strip().upper()
    for key, value in MAROC_VILLES.items():
        if ville_clean == key.upper():
            return value
    return ville.strip().title()


def standardiser_titre(titre_brut):
    """Uniformise les titres de postes."""
    if not isinstance(titre_brut, str):
        return "Inconnu"
    
    # Nettoyer le titre d'abord
    titre_clean = nettoyer_titre_anapec(titre_brut)
    titre_min = titre_clean.lower()
    
    for standard, variations in TITRES_STANDARDS.items():
        if any(var in titre_min for var in variations):
            return standard.title()
    
    # Si pas de match, retourner le titre nettoyé
    return titre_clean if titre_clean else "Autre"


def extraire_competences(texte_description, titre=""):
    """
    Extrait les compétences du texte (description + titre).
    Recherche dans les deux pour maximiser la couverture.
    """
    if not isinstance(texte_description, str):
        texte_description = ""
    if not isinstance(titre, str):
        titre = ""
    
    # Combiner titre et description pour la recherche
    texte_complet = f"{titre} {texte_description}".lower()
    competences_trouvees = set()
    
    # 1. Extraction par correspondance exacte (mots-clés techniques)
    for skill in SKILLS_DICTIONARY:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, texte_complet):
            competences_trouvees.add(skill.capitalize())
    
    # 2. Extraction des niveaux d'études depuis le texte
    niveaux = {
        "Bac": r'\bbac\b|\bbaccalauréat\b',
        "Bac+2": r'\bbac\+2\b|\bbts\b|\bdut\b|\bdeug\b',
        "Bac+3": r'\bbac\+3\b|\blicence\b|\blmd\b',
        "Bac+5": r'\bbac\+5\b|\bmaster\b|\bingénieur\b|\bingenieur\b',
        "Doctorat": r'\bdoctorat\b|\bphd\b|\bthèse\b',
    }
    for niveau, pattern in niveaux.items():
        if re.search(pattern, texte_complet):
            competences_trouvees.add(niveau)
    
    # 3. Extraction des langues mentionnées
    langues_patterns = {
        "Arabe": r'\barabe\b',
        "Français": r'\bfrançais\b|\bfrench\b',
        "Anglais": r'\banglais\b|\benglish\b',
        "Espagnol": r'\bespagnol\b|\bspanish\b',
        "Allemand": r'\ballemand\b|\bgerman\b|\bdeutsch\b',
    }
    for langue, pattern in langues_patterns.items():
        if re.search(pattern, texte_complet):
            competences_trouvees.add(langue)
    
    # 4. Extraction des soft skills implicites depuis le titre
    soft_skills_from_title = {
        "Commercial": ["Communication", "Négociation", "Vente"],
        "Manager": ["Management", "Leadership", "Coordination"],
        "Responsable": ["Management", "Leadership", "Coordination"],
        "Chef": ["Management", "Leadership", "Coordination"],
        "Directeur": ["Management", "Leadership", "Stratégie"],
        "Assistant": ["Organisation", "Communication", "Gestion administrative"],
        "Secrétaire": ["Organisation", "Communication", "Gestion administrative"],
    }
    titre_clean = titre.lower()
    for keyword, skills in soft_skills_from_title.items():
        if keyword.lower() in titre_clean:
            for s in skills:
                competences_trouvees.add(s)
    
    return sorted(list(competences_trouvees))


def nettoyer_texte(texte):
    """Nettoie un texte : espaces multiples, caractères spéciaux, etc."""
    if not isinstance(texte, str):
        return ""
    
    # Remplacer les retours à la ligne multiples par un seul
    texte = re.sub(r'\n\s*\n', '\n', texte)
    # Remplacer les espaces multiples par un seul
    texte = re.sub(r'\s+', ' ', texte)
    # Supprimer les caractères de contrôle
    texte = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', texte)
    
    return texte.strip()


def parser_date(date_str):
    """Parse une date dans différents formats."""
    if not isinstance(date_str, str) or date_str.strip() == "":
        return None
    
    date_str = date_str.strip()
    
    # Formats possibles
    formats = [
        "%d/%m/%Y",      # 16/05/2026
        "%Y-%m-%d",      # 2026-05-16
        "%B %d, %Y",     # May 16, 2026
        "%d %B %Y",      # 16 May 2026
        "%d/%m/%y",      # 16/05/26
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    
    return date_str  # Retourner tel quel si aucun format ne match


def process_bronze_to_silver(date_execution=None):
    """Fonction principale pour lire Bronze, transformer, et écrire Silver."""
    
    if date_execution is None:
        date_execution = datetime.now().strftime("%Y-%m-%d")
    
    # Support pour "test_run" ou une date
    if date_execution == "test_run":
        bronze_dir = "data_lake/bronze/test_run"
        silver_dir = "data_lake/silver/test_run"
    else:
        bronze_dir = f"data_lake/bronze/{date_execution}"
        silver_dir = f"data_lake/silver/{date_execution}"
    
    if not os.path.exists(bronze_dir):
        print(f"Aucune donnée Bronze trouvée pour {date_execution}.")
        return

    # Création du dossier Silver
    os.makedirs(silver_dir, exist_ok=True)

    all_jobs_df = pd.DataFrame()

    # 1. Lecture de tous les fichiers CSV
    print("Lecture des données Bronze...")
    for filename in sorted(os.listdir(bronze_dir)):
        if filename.endswith(".csv"):
            filepath = os.path.join(bronze_dir, filename)
            try:
                df = pd.read_csv(filepath, encoding='utf-8')
                # Ajouter la source (nom du fichier sans _jobs.csv)
                source = filename.replace("_jobs.csv", "")
                df['source'] = source
                all_jobs_df = pd.concat([all_jobs_df, df], ignore_index=True)
                print(f"  - {filename}: {len(df)} jobs")
            except Exception as e:
                print(f"Erreur lors de la lecture de {filename}: {e}")

    if all_jobs_df.empty:
        print("Aucun fichier CSV trouvé ou fichiers vides.")
        return

    print(f"Total: {len(all_jobs_df)} offres brutes chargées.")

    # 2. MAPPING DES COLONNES vers le standard interne
    mapping_colonnes = {
        'url': 'job_url',
        'lien': 'job_url',
        'titre': 'title',
        'poste': 'title',
        'entreprise': 'company',
        'employeur': 'company',
        'ville': 'location',
        'lieu': 'location',
        'description': 'description',
        'profil_recherche': 'description',
        'date': 'date_posted',
        'date_publication': 'date_posted',
    }
    all_jobs_df.rename(columns=mapping_colonnes, inplace=True)

    # Colonnes standards
    colonnes_standards = ['job_url', 'title', 'company', 'location', 'description', 'date_posted', 'source']
    for col in colonnes_standards:
        if col not in all_jobs_df.columns:
            all_jobs_df[col] = None
    
    df_clean = all_jobs_df[colonnes_standards].copy()

    # 3. NETTOYAGE DES DONNÉES
    
    # 3.1. Nettoyage des titres (supprimer les préfixes Anapec)
    df_clean['title'] = df_clean['title'].apply(nettoyer_titre_anapec)
    
    # 3.2. Normalisation des lieux
    df_clean['location'] = df_clean['location'].apply(normaliser_ville)
    
    # 3.3. Nettoyage des descriptions
    df_clean['description'] = df_clean['description'].apply(nettoyer_texte)
    
    # 3.4. Nettoyage des entreprises
    df_clean['company'] = df_clean['company'].apply(lambda x: nettoyer_texte(x) if isinstance(x, str) else None)
    df_clean.loc[df_clean['company'] == '', 'company'] = None
    
    # 3.5. Parsing des dates
    df_clean['date_posted'] = df_clean['date_posted'].apply(parser_date)

    # 4. SUPPRESSION DES DOUBLONS
    
    # 4.1. Supprimer les lignes sans URL ET sans titre (données inutilisables)
    avant = len(df_clean)
    df_clean = df_clean[
        (df_clean['job_url'].notna() & (df_clean['job_url'] != '')) | 
        (df_clean['title'].notna() & (df_clean['title'] != ''))
    ]
    print(f"Supprimé {avant - len(df_clean)} lignes sans URL ni titre.")
    
    # 4.2. Doublons par URL (priorité absolue)
    avant = len(df_clean)
    df_clean = df_clean.drop_duplicates(subset=['job_url'], keep='first')
    print(f"Doublons par URL supprimés: {avant - len(df_clean)}")
    
    # 4.3. Doublons par titre + lieu (pour les offres sans URL unique)
    sans_url = df_clean[df_clean['job_url'].isna() | (df_clean['job_url'] == '')]
    avant = len(sans_url)
    sans_url = sans_url.drop_duplicates(subset=['title', 'location'], keep='first')
    df_clean = pd.concat([
        df_clean[df_clean['job_url'].notna() & (df_clean['job_url'] != '')],
        sans_url
    ], ignore_index=True)
    print(f"Doublons titre+lieu supprimés: {avant - len(sans_url)}")

    print(f"Après dédoublonnage: {len(df_clean)} offres uniques.")

    # 5. ENRICHISSEMENT (NLP & Standardisation)
    print("Standardisation et extraction des compétences...")
    
    # Standardisation des titres
    df_clean['titre_standardise'] = df_clean['title'].apply(standardiser_titre)
    
    # Extraction des compétences (description + titre)
    df_clean['competences_requises'] = df_clean.apply(
        lambda row: extraire_competences(row['description'], row['title']), axis=1)
    df_clean['competences_str'] = df_clean['competences_requises'].apply(lambda x: ", ".join(x))
    
    # Compter les compétences par offre
    df_clean['nb_competences'] = df_clean['competences_requises'].apply(len)

    # 6. VALIDATION FINALE
    # Supprimer les offres vides (pas de titre, pas de description, pas d'URL)
    df_clean = df_clean[
        (df_clean['title'].notna() & (df_clean['title'].str.len() > 2)) |
        (df_clean['description'].notna() & (df_clean['description'].str.len() > 10))
    ]
    
    # Réorganiser les colonnes
    colonnes_finales = [
        'job_url', 'title', 'company', 'location', 'description', 
        'date_posted', 'source', 'titre_standardise', 
        'competences_requises', 'competences_str', 'nb_competences'
    ]
    df_clean = df_clean[[c for c in colonnes_finales if c in df_clean.columns]]

    # 7. SAUVEGARDE EN PARQUET
    silver_filepath = f"{silver_dir}/jobs_cleaned.parquet"
    df_clean.to_parquet(silver_filepath, engine='pyarrow', index=False)
    
    print(f"\nTransformation terminée!")
    print(f"Fichier sauvegardé: {silver_filepath}")
    print(f"Total offres propres: {len(df_clean)}")
    print(f"Sources: {df_clean['source'].value_counts().to_dict()}")
    print(f"Titres standardisés: {df_clean['titre_standardise'].value_counts().head(10).to_dict()}")
    
    # Stats sur les compétences
    all_skills = [s for skills_list in df_clean['competences_requises'] for s in skills_list]
    if all_skills:
        skills_count = pd.Series(all_skills).value_counts().head(10)
        print(f"Top compétences: {skills_count.to_dict()}")


if __name__ == "__main__":
    date_param = sys.argv[1] if len(sys.argv) > 1 else None
    process_bronze_to_silver(date_param)
