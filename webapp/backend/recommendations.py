"""
Job Recommendation Engine.
Implements a deterministic matching algorithm using:
  1. Skill Intersection Matching — overlap between user skills and job skills via bridge_fact_skill
  2. Degree/Title Level Filtering — weights jobs whose titre_standardise correlates with user degree
  3. Location Preference Matching — bonus for jobs in the user's preferred city

Match Score Formula (0-100):
  base_score = (matching_skills / total_job_skills) * 70   [skill overlap weighted 70%]
  degree_bonus = 20 if job title matches degree level       [degree match weighted 20%]
  location_bonus = 10 if job location matches preference    [location match weighted 10%]
  final_score = base_score + degree_bonus + location_bonus
"""

from database import get_cursor, get_connection
from typing import List, Optional


# ─── DEGREE-TO-TITLE MAPPING ─────────────────────────────────────────────────
# Maps user degree levels to job title keywords that are appropriate for that level
# These match the titre_standardise values from silver_layer.py TITRES_STANDARDS

DEGREE_TITLE_MAP = {
    "Doctorat": [
        "data scientist", "ingénieur", "ingenieur", "chercheur", "researcher",
        "architect", "lead", "principal", "directeur", "manager",
    ],
    "Bac+5": [
        "ingénieur", "ingenieur", "data scientist", "data engineer", "data analyst",
        "développeur", "developpeur", "developer", "manager", "responsable",
        "consultant", "architect", "chef de projet", "lead",
    ],
    "Bac+3": [
        "développeur", "developpeur", "developer", "data analyst", "analyste",
        "technicien supérieur", "assistant", "administrateur", "consultant junior",
        "commercial",
    ],
    "Bac+2": [
        "technicien", "assistant", "support", "opérateur", "commercial",
        "agent", "employé", "secrétaire", "comptable",
    ],
    "Bac": [
        "agent", "employé", "ouvrier", "serveur", "vendeur",
        "opérateur", "manutentionnaire", "chauffeur",
    ],
}


def get_user_skills(user_id: int) -> List[dict]:
    """Fetch all skills for a user from user_skills + dim_skill."""
    with get_cursor(dict_cursor=True) as cursor:
        cursor.execute("""
            SELECT ds.skill_id, ds.skill_name
            FROM user_skills us
            JOIN dim_skill ds ON us.skill_id = ds.skill_id
            WHERE us.user_id = %s
        """, (user_id,))
        return [dict(row) for row in cursor.fetchall()]


def calculate_recommendations(
    user_id: int,
    degree_level: Optional[str] = None,
    preferred_city: Optional[str] = None,
    limit: int = 50,
    min_score: float = 5.0,
) -> dict:
    """
    Main recommendation engine.
    Queries the DW to find the best job matches for a user based on:
      1. Skill intersection with bridge_fact_skill
      2. Degree-level title correlation
      3. Location preference matching

    Returns a dict with metadata and sorted recommendations.
    """
    user_skills = get_user_skills(user_id)

    if not user_skills:
        return {
            "total_jobs_analyzed": 0,
            "total_recommendations": 0,
            "user_skill_count": 0,
            "recommendations": [],
        }

    user_skill_ids = [s["skill_id"] for s in user_skills]
    user_skill_names = {s["skill_id"]: s["skill_name"] for s in user_skills}

    # Build the degree title keywords for SQL ILIKE matching
    degree_keywords = []
    if degree_level and degree_level in DEGREE_TITLE_MAP:
        degree_keywords = DEGREE_TITLE_MAP[degree_level]

    with get_cursor(dict_cursor=True) as cursor:
        # ─── MAIN RECOMMENDATION QUERY ────────────────────────────────────
        # This query:
        # 1. Finds all active job postings
        # 2. Counts how many of the user's skills match each job's required skills
        # 3. Calculates a match score based on skill overlap, degree match, and location
        # 4. Returns the top N results sorted by match_score DESC

        cursor.execute("""
            WITH job_skill_counts AS (
                -- Count total skills per posting
                SELECT posting_id, COUNT(*) AS total_skills
                FROM bridge_fact_skill
                GROUP BY posting_id
            ),
            user_skill_matches AS (
                -- Count matching skills per posting
                SELECT 
                    bfs.posting_id,
                    COUNT(*) AS matched_skills,
                    COALESCE(JSON_AGG(
                        json_build_object('name', ds.skill_name, 'category', ds.skill_category)
                    ), '[]'::json) AS matching_skill_names
                FROM bridge_fact_skill bfs
                JOIN dim_skill ds ON bfs.skill_id = ds.skill_id
                WHERE bfs.skill_id = ANY(%s)
                GROUP BY bfs.posting_id
            )
            SELECT 
                fp.posting_id,
                dj.job_title,
                dc.company_name,
                dl.city_name,
                dso.source_name,
                fp.job_link,
                dd.full_date AS date_posted,
                COALESCE(usm.matched_skills, 0) AS skill_match_count,
                COALESCE(jsc.total_skills, 0) AS total_job_skills,
                COALESCE(usm.matching_skill_names, '[]'::json) AS matching_skills,
                
                -- Skill match score (70%% weight): matched / total job skills * 70
                CASE 
                    WHEN COALESCE(jsc.total_skills, 0) > 0 
                    THEN ROUND((COALESCE(usm.matched_skills, 0)::numeric / jsc.total_skills) * 70, 2)
                    ELSE 0
                END AS skill_score,
                
                -- Degree match check
                CASE WHEN dj.job_title IS NOT NULL THEN TRUE ELSE FALSE END AS has_title
                
            FROM fact_job_postings fp
            JOIN dim_jobs dj ON fp.job_id = dj.job_id
            JOIN dim_company dc ON fp.company_id = dc.company_id
            JOIN dim_location dl ON fp.location_id = dl.location_id
            JOIN dim_source dso ON fp.source_id = dso.source_id
            LEFT JOIN dim_date dd ON fp.date_posted_id = dd.date_id
            LEFT JOIN job_skill_counts jsc ON fp.posting_id = jsc.posting_id
            LEFT JOIN user_skill_matches usm ON fp.posting_id = usm.posting_id
            WHERE fp.is_active = TRUE
              AND COALESCE(usm.matched_skills, 0) > 0
            ORDER BY COALESCE(usm.matched_skills, 0) DESC, jsc.total_skills ASC
            LIMIT %s
        """, (user_skill_ids, limit * 3))  # Fetch more for post-processing

        raw_results = cursor.fetchall()

        # Get total jobs analyzed count
        cursor.execute("SELECT COUNT(*) AS cnt FROM fact_job_postings WHERE is_active = TRUE")
        total_jobs = cursor.fetchone()["cnt"]

    # ─── POST-PROCESSING: Apply degree & location bonuses ─────────────────
    recommendations = []

    for row in raw_results:
        row = dict(row)
        skill_score = float(row["skill_score"])
        degree_bonus = 0.0
        location_bonus = 0.0
        degree_match = False
        location_match = False

        # Degree matching (20% bonus)
        if degree_keywords and row["job_title"]:
            job_title_lower = row["job_title"].lower()
            for keyword in degree_keywords:
                if keyword.lower() in job_title_lower:
                    degree_bonus = 20.0
                    degree_match = True
                    break

        # Location matching (10% bonus)
        if preferred_city and row["city_name"]:
            if preferred_city.lower().strip() == row["city_name"].lower().strip():
                location_bonus = 10.0
                location_match = True

        # Final score
        final_score = min(100.0, skill_score + degree_bonus + location_bonus)

        if final_score >= min_score:
            recommendations.append({
                "posting_id": row["posting_id"],
                "job_title": row["job_title"] or "Titre Inconnu",
                "company_name": row["company_name"] or "Confidentiel",
                "city_name": row["city_name"] or "Non spécifié",
                "source_name": row["source_name"] or "Inconnu",
                "job_link": row["job_link"],
                "match_score": round(final_score, 2),
                "skill_match_count": row["skill_match_count"],
                "total_job_skills": row["total_job_skills"],
                "matching_skills": row["matching_skills"] if row["matching_skills"] else [],
                "degree_match": degree_match,
                "location_match": location_match,
                "is_saved_by_user": False,
                "date_posted": row["date_posted"].isoformat() if row["date_posted"] else None,
            })

    # Sort by final match_score descending
    recommendations.sort(key=lambda x: x["match_score"], reverse=True)

    # Trim to requested limit
    recommendations = recommendations[:limit]

    # ─── PERSIST RECOMMENDATIONS to user_recommendations table ────────────
    if recommendations:
        with get_connection() as conn:
            cursor = conn.cursor()
            try:
                for rec in recommendations:
                    cursor.execute("""
                        INSERT INTO user_recommendations 
                            (user_id, posting_id, match_score, skill_match_count, 
                             total_job_skills, degree_match, location_match, calculated_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                        ON CONFLICT (user_id, posting_id, (calculated_at::date))
                        DO UPDATE SET 
                            match_score = EXCLUDED.match_score,
                            skill_match_count = EXCLUDED.skill_match_count,
                            total_job_skills = EXCLUDED.total_job_skills,
                            degree_match = EXCLUDED.degree_match,
                            location_match = EXCLUDED.location_match,
                            calculated_at = NOW()
                    """, (
                        user_id, rec["posting_id"], rec["match_score"],
                        rec["skill_match_count"], rec["total_job_skills"],
                        rec["degree_match"], rec["location_match"],
                    ))
                conn.commit()
            except Exception as e:
                conn.rollback()
                print(f"⚠️  Warning: Could not persist recommendations: {e}")
            finally:
                cursor.close()

    # Check for saved status
    if recommendations:
        with get_cursor(dict_cursor=True) as cursor:
            posting_ids = [r["posting_id"] for r in recommendations]
            cursor.execute("""
                SELECT posting_id FROM user_recommendations
                WHERE user_id = %s AND posting_id = ANY(%s) AND is_saved_by_user = TRUE
            """, (user_id, posting_ids))
            saved_ids = {row["posting_id"] for row in cursor.fetchall()}
            for rec in recommendations:
                rec["is_saved_by_user"] = rec["posting_id"] in saved_ids

    return {
        "total_jobs_analyzed": total_jobs,
        "total_recommendations": len(recommendations),
        "user_skill_count": len(user_skill_ids),
        "recommendations": recommendations,
    }


def toggle_save_job(user_id: int, posting_id: int, is_saved: bool) -> bool:
    """Toggle the saved status of a recommendation for a user."""
    with get_cursor() as cursor:
        cursor.execute("""
            UPDATE user_recommendations
            SET is_saved_by_user = %s, saved_at = CASE WHEN %s THEN NOW() ELSE NULL END
            WHERE user_id = %s AND posting_id = %s
        """, (is_saved, is_saved, user_id, posting_id))

        if cursor.rowcount == 0:
            # Create a new recommendation entry if it doesn't exist
            cursor.execute("""
                INSERT INTO user_recommendations 
                    (user_id, posting_id, match_score, is_saved_by_user, saved_at, calculated_at)
                VALUES (%s, %s, 0, %s, CASE WHEN %s THEN NOW() ELSE NULL END, NOW())
                ON CONFLICT (user_id, posting_id, (calculated_at::date)) DO UPDATE 
                SET is_saved_by_user = EXCLUDED.is_saved_by_user, saved_at = EXCLUDED.saved_at
            """, (user_id, posting_id, is_saved, is_saved))

    return True


def get_saved_jobs(user_id: int) -> List[dict]:
    """Get all jobs saved by a user."""
    with get_cursor(dict_cursor=True) as cursor:
        cursor.execute("""
            SELECT 
                ur.recommendation_id,
                ur.posting_id,
                dj.job_title,
                dc.company_name,
                dl.city_name,
                dso.source_name,
                fp.job_link,
                ur.match_score,
                ur.skill_match_count,
                ur.total_job_skills,
                ur.degree_match,
                ur.location_match,
                ur.saved_at,
                ur.is_saved_by_user,
                dd.full_date AS date_posted
            FROM user_recommendations ur
            JOIN fact_job_postings fp ON ur.posting_id = fp.posting_id
            JOIN dim_jobs dj ON fp.job_id = dj.job_id
            JOIN dim_company dc ON fp.company_id = dc.company_id
            JOIN dim_location dl ON fp.location_id = dl.location_id
            JOIN dim_source dso ON fp.source_id = dso.source_id
            LEFT JOIN dim_date dd ON fp.date_posted_id = dd.date_id
            WHERE ur.user_id = %s AND ur.is_saved_by_user = TRUE
            ORDER BY ur.saved_at DESC
        """, (user_id,))

        results = []
        for row in cursor.fetchall():
            row = dict(row)
            row["date_posted"] = row["date_posted"].isoformat() if row["date_posted"] else None
            row["saved_at"] = row["saved_at"].isoformat() if row["saved_at"] else None
            row["matching_skills"] = []
            results.append(row)

        return results
