"""
SCRAP FINAL FILTERED - Multi-source scraper WITH IT/AI/Digital pre-filter
Only saves jobs matching IT/AI/Informatics keywords. No validation/deletion.
Scrapes ALL jobs from: ANAPEC, JeRecrute, Indeed, LinkedIn
All pages, all sources. Silver layer handles all cleaning/validation.
Output: data_lake/bronze/{YYYY-MM-DD}/
Columns: url, titre, entreprise, ville, description, date
"""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import pandas as pd
import logging
import os
from time import sleep
from datetime import datetime
import random
import re
import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ─── IT / AI / DIGITAL FILTER ─────────────────────────────────────────────────
# From: scraper_indeed.py & scraper_linkedin.py keyword logic
#        + scrap_production_v1.py is_it_ai_job() logic
import re

class NLPJobClassifier:
    """
    Advanced NLP Lexical Scoring Engine for Job Filtering.
    Evaluates semantic signals (TF-IDF style) with positive/negative weighting
    to ensure high recall (catching all IT/AI jobs) and high precision (rejecting noise).
    """
    def __init__(self):
        strong = [
            r"intelligence artificielle", r"artificial intelligence", r"machine learning", r"deep learning",
            r"data scientist", r"data science", r"data engineer", r"data analyst", r"data analyste",
            r"big data", r"data mining", r"nlp", r"natural language processing", r"computer vision",
            r"neural network", r"llm", r"generative ai", r"mlops", r"dataops",
            r"d[eé]veloppeur", r"developer", r"programmeur", r"software engineer", r"full\s?stack",
            r"frontend", r"backend", r"devops", r"site reliability", r"sre", r"microservices",
            r"scrum master", r"product owner", r"tech lead", r"lead dev",
            r"cybersecurit[eé]", r"cybersecurity", r"s[eé]curit[eé] informatique", r"pentest", r"soc", r"siem",
            r"administrateur syst[eè]me", r"administrateur r[eé]seau", r"sysadmin", r"ing[eé]nieur syst[eè]me",
            r"ing[eé]nieur r[eé]seau", r"docker", r"kubernetes", r"terraform", r"ansible", r"vmware",
            r"python", r"java", r"javascript", r"typescript", r"react", r"angular", r"vue\.?js", r"node\.?js",
            r"php", r"laravel", r"symfony", r"django", r"spring boot", r"c\+\+", r"c#", r"golang", r"rust",
            r"aws", r"azure", r"gcp", r"power bi", r"tableau software", r"sql", r"nosql", r"api rest", r"graphql"
        ]
        
        medium = [
            r"informatique", r"base de donn[eé]es", r"database", r"cloud", r"api", r"erp", r"crm", r"sap",
            r"salesforce", r"odoo", r"business intelligence", r"bi", r"data warehouse", r"etl", r"iot",
            r"blockchain", r"ux designer", r"ui designer", r"helpdesk", r"it support", r"support technique",
            r"maintenance informatique", r"technicien it", r"technicien informatique", r"agile", r"syst[eè]me d'information",
            r"transformation digitale", r"transformation num[eé]rique"
        ]
        
        weak = [
            r"logiciel", r"syst[eè]me", r"r[eé]seau", r"digital", r"num[eé]rique", r"d[eé]veloppement",
            r"infrastructure", r"serveur", r"automatisation", r"reporting", r"dashboard", r"analytics", r"algorithme",
            r"int[eé]gration", r"d[eé]ploiement", r"web"
        ]
        
        negative = [
            r"restaurant", r"restauration", r"serveur\s*(?:en\s*)?restauration", r"cuisine", r"cuisinier",
            r"m[eé]nage", r"nettoyage", r"femme de chambre", r"plombier", r"chauffeur", r"livreur", r"boulanger",
            r"boucher", r"caissier", r"caissi[eè]re", r"rayonniste", r"magasinier", r"infirmier", r"m[eé]decin",
            r"coiffeur", r"esth[eé]ticienne", r"serveur\s*(?:de\s*)?caf[eé]", r"barista", r"barman", r"aide\s*soignant",
            r"ouvrier", r"ma[cç]on", r"menuisier", r"vigile", r"agent de s[eé]curit[eé]", r"h[oô]tel", r"h[oô]tellerie",
            r"tourisme", r"r[eé]ceptionniste", r"b[aâ]timent", r"chantier", r"usine", r"vendeur", r"vendeuse"
        ]

        # Helper to wrap words with lookbehind/lookahead for clean boundary matching
        def make_regex(word_list):
            bounded = [rf"(?<!\w){w}(?!\w)" for w in word_list]
            return re.compile("|".join(bounded), re.IGNORECASE)

        self.strong_re = make_regex(strong)
        self.medium_re = make_regex(medium)
        self.weak_re = make_regex(weak)
        self.negative_re = make_regex(negative)

    def is_it_ai_job(self, title, description=""):
        if not isinstance(title, str):
            return False
            
        title = title.lower()
        description = (description or "").lower()
        text = f"{title} {description}"
        
        # 1. Fast path: Negative title match completely overrides
        if self.negative_re.search(title):
            return False
            
        # 2. Fast path: Strong title match is an automatic pass
        if self.strong_re.search(title):
            return True
            
        # 3. Deep Analysis Path (Lexical Scoring)
        # Using set() to count unique matched terms (prevents keyword stuffing)
        strong_hits = set(self.strong_re.findall(text))
        medium_hits = set(self.medium_re.findall(text))
        weak_hits = set(self.weak_re.findall(text))
        negative_hits = set(self.negative_re.findall(text))
        
        score = (len(strong_hits) * 10) + (len(medium_hits) * 5) + (len(weak_hits) * 2) - (len(negative_hits) * 10)
        
        # Boost score if medium/weak keywords are actually in the Title
        title_medium_hits = set(self.medium_re.findall(title))
        title_weak_hits = set(self.weak_re.findall(title))
        
        score += len(title_medium_hits) * 5
        score += len(title_weak_hits) * 2
        
        return score >= 10

nlp_classifier = NLPJobClassifier()

def is_it_ai_job(title, description=""):
    """
    Returns True if the job is classified as IT/AI/Informatics 
    using the NLP Lexical Scoring Engine.
    """
    return nlp_classifier.is_it_ai_job(title, description)



# ─── LOGGING ─────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ─── CONSTANTS ────────────────────────────────────────────────────────────────
MAX_RETRIES = 3
WAIT_TIMEOUT = 15
SCRIPT_TIMEOUT = 30

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
]

# Indeed / LinkedIn search keywords (broad — no topic filter here)
INDEED_KEYWORDS = [
    "informatique", "developpeur", "ingenieur", "data", "logiciel",
    "reseau", "systeme", "cloud", "cybersecurite", "digital",
    "web", "mobile", "java", "python", "javascript",
]

LINKEDIN_KEYWORDS = [
    "informatique", "developpeur", "ingenieur", "data", "logiciel",
    "reseau", "systeme", "cloud", "cybersecurite", "digital",
    "web", "mobile", "java", "python", "javascript",
]

LOCATION_INDEED = "Maroc"
LOCATION_LINKEDIN = "Morocco"


# ─── HELPERS ──────────────────────────────────────────────────────────────────

def get_random_ua():
    return random.choice(USER_AGENTS)


def create_driver(headless=True):
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-extensions")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(f"--user-agent={get_random_ua()}")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    remote_url = os.environ.get("SELENIUM_REMOTE_URL")
    if remote_url:
        logger.info(f"Connecting to remote selenium at: {remote_url}")
        driver = webdriver.Remote(command_executor=remote_url, options=options)
    else:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
    try:
        driver.execute_cdp_cmd("Network.setUserAgentOverride", {"userAgent": get_random_ua()})
    except Exception as e:
        # Remote webdriver might not support execute_cdp_cmd
        logger.debug(f"Could not override user agent via CDP: {e}")
        
    driver.set_page_load_timeout(SCRIPT_TIMEOUT)
    driver.set_script_timeout(SCRIPT_TIMEOUT)
    return driver


def random_sleep(a=1, b=3):
    sleep(random.uniform(a, b))


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def get_csv_path(source, date_str):
    d = f"data_lake/bronze/{date_str}"
    ensure_dir(d)
    return f"{d}/{source}_jobs.csv"


def save_jobs(jobs, source, date_str):
    """Append jobs list to CSV. No deduplication, no validation."""
    if not jobs:
        logger.info(f"[{source.upper()}] No jobs to save.")
        return
    path = get_csv_path(source, date_str)
    df_new = pd.DataFrame(jobs)
    if os.path.exists(path):
        df_existing = pd.read_csv(path, encoding="utf-8")
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        df_combined.to_csv(path, index=False, encoding="utf-8")
        logger.info(f"[{source.upper()}] Appended {len(jobs)} jobs → total {len(df_combined)} in {path}")
    else:
        df_new.to_csv(path, index=False, encoding="utf-8")
        logger.info(f"[{source.upper()}] Created {path} with {len(jobs)} jobs")


# ─── ANAPEC DETAIL PAGE ───────────────────────────────────────────────────────

_anapec_session = None

def _get_anapec_session():
    global _anapec_session
    if _anapec_session is None:
        _anapec_session = requests.Session()
        _anapec_session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "http://anapec.org/sigec-app-rv/fr/chercheurs/resultat_recherche/tout:all",
        })
    return _anapec_session


def scrape_anapec_detail(detail_url):
    """Fetch company name + full description from an Anapec detail page.

    Company extraction strategy (anapec.org detail pages):
      1. span#raisonModal  — present when the employer chose to show their name
      2. First <p> under the 'Description de l'entreprise' <h1> block that
         does NOT start with 'Secteur' (fallback when the span is absent)
      3. Empty string when the company is anonymous
    """
    company, description = "", ""
    if not detail_url:
        return company, description
    try:
        session = _get_anapec_session()
        resp = session.get(detail_url, timeout=10, verify=False)
        if resp.status_code != 200:
            return company, description
        try:
            html = resp.content.decode("utf-8")
        except UnicodeDecodeError:
            html = resp.content.decode("latin-1")

        soup = BeautifulSoup(html, "html.parser")

        # ── Company: Strategy 1 — span#raisonModal ───────────────────────────
        raison_span = soup.select_one("span#raisonModal")
        if raison_span:
            candidate = raison_span.get_text(strip=True)
            # Strip the "pas de logo" artifact sometimes appended by the site
            candidate = re.sub(r'pas de logo$', '', candidate, flags=re.IGNORECASE).strip()
            if candidate and len(candidate) > 2:
                company = candidate

        # ── Company: Strategy 2 — "Description de l'entreprise" h1 block ────
        if not company:
            for h1 in soup.find_all("h1"):
                if "description de l" in h1.get_text(strip=True).lower() and "entreprise" in h1.get_text(strip=True).lower():
                    # Walk siblings until the next h1 and pick the first
                    # meaningful paragraph that is NOT a sector/activity line
                    nxt = h1.find_next_sibling()
                    while nxt and nxt.name != "h1":
                        if nxt.name == "p":
                            txt = nxt.get_text(separator=" ", strip=True)
                            # Ignore lines that only describe the sector/activity
                            if txt and not txt.lower().startswith("secteur") and len(txt) > 2:
                                candidate = txt.rstrip(",").strip()
                                if candidate:
                                    company = candidate
                                    break
                        nxt = nxt.find_next_sibling()
                    break  # stop after the first matching h1

        # ── Description: parse all h1 sections ───────────────────────────────
        for s in soup.find_all(["script", "style"]):
            s.decompose()

        headings = soup.find_all("h1")
        sections = {}
        for h in headings:
            heading_text = h.get_text(strip=True)
            parts = []
            nxt = h.find_next_sibling()
            while nxt and nxt.name != "h1":
                txt = ""
                if nxt.name == "p":
                    nested = nxt.find_all("p")
                    if nested:
                        for s in nxt.strings:
                            s = s.strip()
                            if s and len(s) > 3:
                                txt = s
                                break
                    else:
                        txt = nxt.get_text(strip=True)
                else:
                    txt = nxt.get_text(strip=True)
                if txt:
                    parts.append(txt)
                nxt = nxt.find_next_sibling()
            sections[heading_text] = parts

        desc_parts = []
        for heading, parts in sections.items():
            if heading and parts:
                desc_parts.append(f"{heading}: {' '.join(parts)}")
        description = "\n".join(desc_parts)

    except Exception as e:
        logger.debug(f"Anapec detail error {detail_url}: {e}")
    return company, description


# ─── ANAPEC SCRAPER (ALL PAGES) ───────────────────────────────────────────────

def scrape_anapec(max_pages=None, date_str=None):
    logger.info("=" * 70)
    logger.info("ANAPEC — ALL PAGES — NO FILTER")
    logger.info("=" * 70)

    driver = create_driver(headless=True)
    new_jobs = []
    current_page = 1
    consecutive_empty = 0
    MAX_CONSECUTIVE_EMPTY = 3
    ABSOLUTE_MAX = 700

    try:
        while True:
            effective_max = min(max_pages or ABSOLUTE_MAX, ABSOLUTE_MAX)
            if current_page > effective_max:
                logger.info(f"[ANAPEC] Reached page limit ({effective_max}).")
                break

            page_url = f"https://anapec.ma/home-page-o1/chercheur-emploi/offres-demploi/?pg={current_page}"
            print(f"[ANAPEC] Scraping page {current_page}...", flush=True)

            try:
                driver.get(page_url)
                random_sleep(3, 5)
                WebDriverWait(driver, WAIT_TIMEOUT).until(
                    EC.presence_of_all_elements_located((By.CLASS_NAME, "offre"))
                )
                random_sleep(1, 2)

                html = driver.page_source
                soup = BeautifulSoup(html, "html.parser")
                job_cards = soup.find_all("div", class_="offre")

                if not job_cards:
                    consecutive_empty += 1
                    logger.warning(f"[ANAPEC] Page {current_page}: 0 cards. Empty streak: {consecutive_empty}")
                    if consecutive_empty >= MAX_CONSECUTIVE_EMPTY:
                        break
                    current_page += 1
                    continue
                else:
                    consecutive_empty = 0

                print(f"[ANAPEC] Page {current_page}: {len(job_cards)} cards found.", flush=True)
                page_count = 0

                for job_card in job_cards:
                    try:
                        link_tag = job_card.find("a", href=True)
                        job_url = link_tag["href"] if link_tag else ""
                        if job_url and not job_url.startswith("http"):
                            job_url = f"https://anapec.ma{job_url}"

                        date_tags = job_card.find_all("p", class_="offre-date")
                        title = date_tags[0].text.strip() if date_tags else ""

                        location_tag = job_card.find("h3", class_="offre-subtitle")
                        location = ""
                        if location_tag:
                            for icon in location_tag.find_all("i"):
                                icon.decompose()
                            location = location_tag.text.strip()

                        date_posted = date_tags[1].text.strip() if len(date_tags) > 1 else ""

                        company, description = "", ""
                        if job_url:
                            company, description = scrape_anapec_detail(job_url)
                            random_sleep(0.3, 0.8)

                        if is_it_ai_job(title, description):
                            new_jobs.append({
                                "url": job_url,
                                "titre": title,
                                "entreprise": company,
                                "ville": location,
                                "description": description,
                                "date": date_posted,
                            })
                            page_count += 1
                        else:
                            logger.debug(f"[ANAPEC] Filtered out: {title[:50]}")

                    except Exception as e:
                        logger.debug(f"[ANAPEC] Job error: {e}")
                        continue

                print(f"[ANAPEC] Page {current_page}: {page_count} jobs saved.", flush=True)

                # Save after each page
                save_jobs(new_jobs, "anapec", date_str)
                new_jobs = []
                current_page += 1

            except TimeoutException:
                logger.warning(f"[ANAPEC] Timeout on page {current_page}")
                consecutive_empty += 1
                if consecutive_empty >= MAX_CONSECUTIVE_EMPTY:
                    break
                current_page += 1
                random_sleep(5, 10)
            except Exception as e:
                logger.error(f"[ANAPEC] Error on page {current_page}: {e}")
                current_page += 1
                random_sleep(3, 6)

    finally:
        driver.quit()
    logger.info("[ANAPEC] Done.")


# ─── JERECRUIT SCRAPER (ALL PAGES) ────────────────────────────────────────────

def scrape_jerecruit(max_pages=None, date_str=None):
    logger.info("=" * 70)
    logger.info("JERECRUIT — ALL PAGES — NO FILTER")
    logger.info("=" * 70)

    driver = create_driver(headless=True)
    new_jobs = []
    current_page = 1
    consecutive_empty = 0
    MAX_CONSECUTIVE_EMPTY = 3

    try:
        while True:
            if max_pages and current_page > max_pages:
                break

            if current_page == 1:
                page_url = "https://www.je-recrute.com/category/maroc-job/"
            else:
                page_url = f"https://www.je-recrute.com/category/maroc-job/page/{current_page}/"

            print(f"[JERECRUIT] Scraping page {current_page}...", flush=True)

            try:
                driver.get(page_url)
                random_sleep(2, 4)
                WebDriverWait(driver, WAIT_TIMEOUT).until(
                    EC.presence_of_all_elements_located((By.CLASS_NAME, "td-module-title"))
                )
                random_sleep(1, 2)

                html = driver.page_source
                soup = BeautifulSoup(html, "html.parser")
                job_titles = soup.find_all("h3", class_="entry-title td-module-title")

                if not job_titles:
                    consecutive_empty += 1
                    if consecutive_empty >= MAX_CONSECUTIVE_EMPTY:
                        break
                    current_page += 1
                    continue
                else:
                    consecutive_empty = 0

                print(f"[JERECRUIT] Page {current_page}: {len(job_titles)} listings.", flush=True)
                page_count = 0

                for job_title_tag in job_titles:
                    try:
                        link_tag = job_title_tag.find("a", href=True)
                        job_url = link_tag["href"] if link_tag else ""
                        title = link_tag.text.strip() if link_tag else ""

                        description, company, location, date_posted = "", "", "", ""

                        if job_url:
                            driver.get(job_url)
                            random_sleep(1, 2)
                            detail_html = driver.page_source
                            detail_soup = BeautifulSoup(detail_html, "html.parser")

                            post_content = detail_soup.find("div", class_=lambda c: c and "td-post-content" in c)
                            if post_content:
                                description = post_content.get_text(separator=" ").strip()

                            company_match = re.match(
                                r'^([A-Z\u00C0-\u024F][A-Za-z\u00C0-\u024F\s&\-\.]+?)\s+(?:[Rr]ecrute|[Rr]ecrutement|[Cc]oncours|[Oo]ffre|[Aa]ppel|[Aa]nnonce)', title)
                            if company_match:
                                company = company_match.group(1).strip()

                            location_match = re.search(
                                r'\b[a\u00e0]\s+([A-Z\u00C0-\u024F][A-Za-z\u00C0-\u024F\s\-]+?)\s*[:\u00a0]', title)
                            if location_match:
                                location = location_match.group(1).strip()

                            date_elem = detail_soup.find("time", class_="entry-date")
                            if date_elem:
                                date_posted = date_elem.get_text().strip()

                            driver.get(page_url)
                            random_sleep(1, 2)
                            try:
                                WebDriverWait(driver, 10).until(
                                    EC.presence_of_all_elements_located((By.CLASS_NAME, "td-module-title"))
                                )
                            except Exception:
                                pass

                        if is_it_ai_job(title, description):
                            new_jobs.append({
                                "url": job_url,
                                "titre": title,
                                "entreprise": company,
                                "ville": location,
                                "description": description,
                                "date": date_posted,
                            })
                            page_count += 1
                        else:
                            logger.debug(f"[JERECRUIT] Filtered out: {title[:50]}")

                    except Exception as e:
                        logger.debug(f"[JERECRUIT] Job error: {e}")
                        try:
                            driver.get(page_url)
                        except Exception:
                            pass
                        continue

                print(f"[JERECRUIT] Page {current_page}: {page_count} jobs saved.", flush=True)
                save_jobs(new_jobs, "jerecruit", date_str)
                new_jobs = []
                current_page += 1

            except Exception as e:
                logger.error(f"[JERECRUIT] Error on page {current_page}: {e}")
                current_page += 1
                random_sleep(3, 6)

    finally:
        driver.quit()
    logger.info("[JERECRUIT] Done.")


# ─── INDEED SCRAPER (ALL PAGES, KEYWORD LOOP) ─────────────────────────────────

def scrape_indeed(keywords=None, max_pages=5, location=LOCATION_INDEED, date_str=None):
    logger.info("=" * 70)
    logger.info("INDEED — ALL PAGES — NO FILTER")
    logger.info("=" * 70)

    if keywords is None:
        keywords = INDEED_KEYWORDS

    driver = create_driver(headless=True)
    all_jobs = []

    try:
        for keyword in keywords:
            print(f"[INDEED] Keyword: '{keyword}'", flush=True)
            keyword_url = keyword.replace(" ", "%20")
            pages_to_scrape = max_pages if max_pages is not None else 5

            for page in range(pages_to_scrape):
                start = page * 10
                page_url = f"https://ma.indeed.com/jobs?q={keyword_url}&l={location}&start={start}"
                print(f"[INDEED]   Page {page + 1}: {page_url}", flush=True)

                try:
                    driver.get(page_url)
                    random_sleep(5, 9)
                    try:
                        WebDriverWait(driver, WAIT_TIMEOUT).until(
                            EC.presence_of_all_elements_located((By.CLASS_NAME, "job_seen_beacon"))
                        )
                    except TimeoutException:
                        logger.warning(f"[INDEED] Timeout page {page + 1}, keyword '{keyword}'")
                        break

                    html = driver.page_source
                    soup = BeautifulSoup(html, "html.parser")
                    job_cards = soup.find_all("div", class_="job_seen_beacon")

                    if not job_cards:
                        logger.info(f"[INDEED] No cards on page {page + 1} for '{keyword}'. Stopping keyword.")
                        break

                    print(f"[INDEED]   Found {len(job_cards)} cards.", flush=True)

                    for card in job_cards:
                        try:
                            title_elem = card.find("h2")
                            title = title_elem.get_text(strip=True) if title_elem else ""

                            link_elem = card.find("a")
                            href = link_elem.get("href", "") if link_elem else ""
                            job_url = f"https://ma.indeed.com{href}" if href and not href.startswith("http") else href

                            company_elem = card.find("span", class_="companyName") or \
                                           card.find("span", {"data-testid": "company-name"})
                            company = company_elem.get_text(strip=True) if company_elem else ""

                            location_elem = card.find("div", class_="companyLocation") or \
                                            card.find("div", {"data-testid": "text-location"})
                            card_location = location_elem.get_text(strip=True) if location_elem else ""

                            date_elem = card.find("span", class_="date") or \
                                        card.find("div", class_="date") or \
                                        card.find(attrs={"data-testid": "date-posted"})
                            date_posted = date_elem.get_text(strip=True) if date_elem else ""

                            snippet_elem = card.find("div", class_="job-snippet") or \
                                           card.find(attrs={"data-testid": "job-snippet"})
                            description = snippet_elem.get_text(strip=True) if snippet_elem else ""

                            if title and is_it_ai_job(title, description):
                                all_jobs.append({
                                    "url": job_url,
                                    "titre": title,
                                    "entreprise": company,
                                    "ville": card_location,
                                    "description": description,
                                    "date": date_posted,
                                })
                        except Exception as e:
                            logger.debug(f"[INDEED] Card error: {e}")
                            continue

                    random_sleep(4, 8)

                except Exception as e:
                    logger.error(f"[INDEED] Page error: {e}")
                    break

            random_sleep(10, 20)

    except Exception as e:
        logger.error(f"[INDEED] Scraper failed: {e}")
    finally:
        driver.quit()

    if all_jobs:
        save_jobs(all_jobs, "indeed", date_str)
    logger.info(f"[INDEED] Done. {len(all_jobs)} total jobs.")
    return len(all_jobs)


_linkedin_session = None

def _get_linkedin_session():
    global _linkedin_session
    if _linkedin_session is None:
        _linkedin_session = requests.Session()
        _linkedin_session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        })
    return _linkedin_session

def scrape_linkedin_detail(detail_url):
    """Fetch job description from LinkedIn job detail page."""
    description = ""
    if not detail_url:
        return description
    try:
        session = _get_linkedin_session()
        resp = session.get(detail_url, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "html.parser")
            desc_elem = soup.find("div", class_="show-more-less-html__markup") or \
                        soup.find("div", class_="description__text")
            if desc_elem:
                description = desc_elem.get_text(separator=" ", strip=True)
    except Exception as e:
        logger.debug(f"LinkedIn detail error {detail_url}: {e}")
    return description


# ─── LINKEDIN SCRAPER (ALL PAGES, KEYWORD LOOP) ───────────────────────────────

def scrape_linkedin(keywords=None, max_pages=2, location=LOCATION_LINKEDIN, date_str=None):
    logger.info("=" * 70)
    logger.info("LINKEDIN — ALL PAGES — NO FILTER")
    logger.info("=" * 70)

    if keywords is None:
        keywords = LINKEDIN_KEYWORDS

    driver = create_driver(headless=True)
    all_jobs = []

    try:
        for keyword in keywords:
            print(f"[LINKEDIN] Keyword: '{keyword}'", flush=True)
            keyword_url = keyword.replace(" ", "%20")
            pages_to_scrape = max_pages if max_pages is not None else 2

            for page in range(pages_to_scrape):
                start = page * 25
                page_url = (
                    f"https://www.linkedin.com/jobs/search/"
                    f"?keywords={keyword_url}&location={location}&start={start}"
                )
                print(f"[LINKEDIN]   Page {page + 1}: {page_url}", flush=True)

                try:
                    driver.get(page_url)
                    random_sleep(6, 10)
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    random_sleep(4, 7)

                    html = driver.page_source
                    soup = BeautifulSoup(html, "html.parser")
                    cards = soup.find_all("div", class_="base-card")
                    if not cards:
                        cards = soup.find_all("div", class_="job-search-card")

                    print(f"[LINKEDIN]   Found {len(cards)} cards.", flush=True)

                    for card in cards:
                        try:
                            title_elem = card.find("h3", class_="base-search-card__title")
                            title = title_elem.get_text(strip=True) if title_elem else ""

                            company_elem = card.find("h4", class_="base-search-card__subtitle")
                            company = company_elem.get_text(strip=True) if company_elem else ""

                            location_elem = card.find("span", class_="job-search-card__location")
                            card_location = location_elem.get_text(strip=True) if location_elem else location

                            link_elem = card.find("a", class_="base-card__full-link") or card.find("a")
                            job_url = link_elem.get("href", "") if link_elem else ""

                            date_elem = card.find("time", class_="job-search-card__listdate")
                            date_posted = date_elem.get("datetime", "") if date_elem else ""

                            # Optimization: Skip fetching detail if title is strictly negative
                            if nlp_classifier.negative_re.search(title):
                                continue

                            # Extract job description
                            description = ""
                            if job_url:
                                description = scrape_linkedin_detail(job_url)
                                random_sleep(1, 3)

                            if title and is_it_ai_job(title, description):
                                all_jobs.append({
                                    "url": job_url,
                                    "titre": title,
                                    "entreprise": company,
                                    "ville": card_location,
                                    "description": description,
                                    "date": date_posted,
                                })
                        except Exception as e:
                            logger.debug(f"[LINKEDIN] Card error: {e}")
                            continue

                    random_sleep(5, 10)

                except Exception as e:
                    logger.error(f"[LINKEDIN] Page error: {e}")
                    continue

            random_sleep(10, 20)

    except Exception as e:
        logger.error(f"[LINKEDIN] Scraper failed: {e}")
    finally:
        driver.quit()

    if all_jobs:
        save_jobs(all_jobs, "linkedin", date_str)
    logger.info(f"[LINKEDIN] Done. {len(all_jobs)} total jobs.")
    return len(all_jobs)


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    date_str = datetime.now().strftime("%Y-%m-%d")

    print("\n" + "=" * 70, flush=True)
    print("SCRAP FINAL FILTERED — ALL SOURCES — ALL PAGES — IT/AI FILTER ACTIVE", flush=True)
    print(f"Output: data_lake/bronze/{date_str}/", flush=True)
    print("=" * 70 + "\n", flush=True)

    results = {}

    

    # ── JERECRUIT ──
    """try:
        scrape_jerecruit(max_pages=None, date_str=date_str)
        results["jerecruit"] = "done"
    except Exception as e:
        logger.error(f"JERECRUIT failed: {e}")
        results["jerecruit"] = "failed"

    # ── INDEED ──
    try:
        scrape_indeed(max_pages=25, date_str=date_str)
        results["indeed"] = "done"
    except Exception as e:
        logger.error(f"INDEED failed: {e}")
        results["indeed"] = "failed"
"""
    # ── LINKEDIN ──
    try:
        scrape_linkedin(max_pages=3, date_str=date_str)
        results["linkedin"] = "done"
    except Exception as e:
        logger.error(f"LINKEDIN failed: {e}")
        results["linkedin"] = "failed"

    # ── ANAPEC ──
    """try:
        scrape_anapec(max_pages=None, date_str=date_str)
        results["anapec"] = "done"
    except Exception as e:
        logger.error(f"ANAPEC failed: {e}")
        results["anapec"] = "failed"
"""
    print("\n" + "=" * 70, flush=True)
    print("SCRAPING SUMMARY", flush=True)
    print("=" * 70, flush=True)
    for src, status in results.items():
        print(f"  {src.upper():12} → {status}", flush=True)
    print(f"\nData saved to: data_lake/bronze/{date_str}/", flush=True)
    print("Next step: Run silver_layer.py to clean and enrich.\n", flush=True)
