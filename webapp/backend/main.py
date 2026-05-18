"""
MatchWork — Main FastAPI Application
Complete REST API for authentication, profile management, and job recommendations.
Reads from the existing job_intelligent_dw PostgreSQL Data Warehouse.
"""

import sys
import os

# Fix Windows console encoding for emoji/unicode characters
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

# Ensure the backend directory is in the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from contextlib import asynccontextmanager

from config import APP_TITLE, APP_VERSION, CORS_ORIGINS
from database import init_webapp_schema, get_cursor, close_pool
from auth import (
    create_user, authenticate_user, get_current_user,
    create_access_token, hash_password,
)
from models import (
    SignupRequest, LoginRequest, AuthResponse,
    ProfileUpdate, UserProfile,
    RecommendationResponse, SaveJobRequest,
)
from recommendations import calculate_recommendations, toggle_save_job, get_saved_jobs


# ─── LIFESPAN ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: initialize web app schema. Shutdown: close DB pool."""
    print(f"🚀 Starting {APP_TITLE} v{APP_VERSION}...")
    try:
        init_webapp_schema()
        print("✅ Database connection established and schema ready.")
    except Exception as e:
        print(f"⚠️  Database initialization warning: {e}")
        print("   The app will start, but DB features may not work until PostgreSQL is available.")
    yield
    close_pool()
    print("👋 Application shut down.")


# ─── APP INSTANCE ─────────────────────────────────────────────────────────────

app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description="Intelligent Job Recommendation Platform — Powered by your Data Warehouse",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files
matchwork_frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "matchwork_frontend", "dist")
if os.path.exists(matchwork_frontend_dir):
    assets_dir = os.path.join(matchwork_frontend_dir, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
        print(f"✅ Mounted /assets from {assets_dir}")
    app.mount("/static", StaticFiles(directory=matchwork_frontend_dir), name="static")
    print(f"✅ Frontend static files mounted from {matchwork_frontend_dir}")
else:
    print(f"⚠️  Frontend dist folder not found at {matchwork_frontend_dir}")
    print("   Run 'npm run build' in matchwork_frontend to build the frontend.")


# ─── ROOT & FRONTEND ROUTES ──────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_frontend():
    """Serve the main frontend HTML page."""
    matchwork_frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "matchwork_frontend", "dist")
    index_path = os.path.join(matchwork_frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return JSONResponse({"message": f"{APP_TITLE} API is running", "version": APP_VERSION})


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        with get_cursor() as cursor:
            cursor.execute("SELECT 1")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {"status": "ok", "database": db_status, "version": APP_VERSION}


# ─── AUTH ENDPOINTS ───────────────────────────────────────────────────────────

@app.post("/api/auth/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(req: SignupRequest):
    """Register a new user account."""
    user = create_user(
        full_name=req.full_name,
        email=req.email,
        password=req.password,
        phone_number=req.phone_number,
    )
    token = create_access_token(data={"sub": str(user["user_id"]), "email": user["email"]})
    return AuthResponse(access_token=token, user=user)


@app.post("/api/auth/login", response_model=AuthResponse)
async def login(req: LoginRequest):
    """Authenticate and get an access token."""
    user = authenticate_user(email=req.email, password=req.password)
    token = create_access_token(data={"sub": str(user["user_id"]), "email": user["email"]})
    return AuthResponse(access_token=token, user=user)


# ─── PROFILE ENDPOINTS ───────────────────────────────────────────────────────

@app.get("/api/user/profile")
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get the authenticated user's profile including their skills."""
    return current_user


@app.post("/api/user/profile")
async def update_profile(update: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    """Update the authenticated user's profile and skills."""
    user_id = current_user["user_id"]

    with get_cursor(dict_cursor=True) as cursor:
        # Build dynamic UPDATE query for non-None fields
        updates = []
        values = []

        field_map = {
            "full_name": update.full_name,
            "phone_number": update.phone_number,
            "degree_level": update.degree_level,
            "field_of_study": update.field_of_study,
            "years_of_experience": update.years_of_experience,
            "preferred_city": update.preferred_city,
            "bio": update.bio,
        }

        for col, val in field_map.items():
            if val is not None:
                updates.append(f"{col} = %s")
                values.append(val)

        if updates:
            # Check if profile is now complete enough
            has_degree = update.degree_level is not None or current_user.get("degree_level") is not None
            has_skills = update.skill_ids is not None and len(update.skill_ids) > 0
            if not has_skills:
                has_skills = len(current_user.get("skills", [])) > 0

            updates.append("profile_completed = %s")
            values.append(has_degree and has_skills)

            updates.append("updated_at = NOW()")
            values.append(user_id)

            query = f"UPDATE app_users SET {', '.join(updates)} WHERE user_id = %s"
            cursor.execute(query, values)

        # Update skills if provided
        if update.skill_ids is not None:
            # Remove existing skills
            cursor.execute("DELETE FROM user_skills WHERE user_id = %s", (user_id,))

            # Insert new skills (validate each skill_id exists in dim_skill)
            if update.skill_ids:
                for skill_id in update.skill_ids:
                    cursor.execute(
                        "SELECT skill_id FROM dim_skill WHERE skill_id = %s", (skill_id,)
                    )
                    if cursor.fetchone():
                        cursor.execute(
                            "INSERT INTO user_skills (user_id, skill_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                            (user_id, skill_id),
                        )

        # Fetch updated profile
        cursor.execute("""
            SELECT user_id, full_name, email, phone_number,
                   degree_level, field_of_study, years_of_experience,
                   preferred_city, bio, profile_completed, created_at
            FROM app_users WHERE user_id = %s
        """, (user_id,))
        user = dict(cursor.fetchone())
        user["created_at"] = user["created_at"].isoformat() if user["created_at"] else None

        # Fetch updated skills
        cursor.execute("""
            SELECT ds.skill_id, ds.skill_name, ds.skill_category, us.proficiency_level
            FROM user_skills us
            JOIN dim_skill ds ON us.skill_id = ds.skill_id
            WHERE us.user_id = %s
            ORDER BY ds.skill_name
        """, (user_id,))
        user["skills"] = [dict(row) for row in cursor.fetchall()]

    return user


# ─── SKILLS ENDPOINTS ────────────────────────────────────────────────────────

@app.get("/api/skills")
async def list_skills(
    search: str = Query(None, description="Search skills by name"),
    limit: int = Query(200, ge=1, le=500),
):
    """
    List all available skills from dim_skill.
    Used to populate the skill selection UI.
    """
    with get_cursor(dict_cursor=True) as cursor:
        if search:
            cursor.execute("""
                SELECT skill_id, skill_name, skill_category
                FROM dim_skill
                WHERE LOWER(skill_name) LIKE %s AND skill_category IN ('IT/AI', 'Language')
                ORDER BY skill_category, skill_name
                LIMIT %s
            """, (f"%{search.lower()}%", limit))
        else:
            cursor.execute("""
                SELECT skill_id, skill_name, skill_category
                FROM dim_skill
                WHERE skill_category IN ('IT/AI', 'Language')
                ORDER BY skill_category, skill_name
                LIMIT %s
            """, (limit,))

        skills = [dict(row) for row in cursor.fetchall()]
    return {"skills": skills, "total": len(skills)}


# ─── RECOMMENDATION ENDPOINTS ────────────────────────────────────────────────

@app.get("/api/jobs/recommendations")
async def get_recommendations(
    limit: int = Query(100, ge=1, le=500, description="Max results"),
    min_score: float = Query(0.0, ge=0, le=100, description="Minimum match score"),
    current_user: dict = Depends(get_current_user),
):
    """
    Get personalized job recommendations for the authenticated user.
    If the user has no skills, returns top active jobs instead of raising an error.
    """
    if not current_user.get("skills"):
        # No skills set — return all active jobs as a fallback so the UI isn't empty
        with get_cursor(dict_cursor=True) as cursor:
            cursor.execute("""
                SELECT
                    fp.posting_id,
                    dj.job_title,
                    dc.company_name,
                    dl.city_name   AS location,
                    dso.source_name,
                    fp.job_link,
                    dd.full_date   AS date_posted,
                    (
                        SELECT COALESCE(JSON_AGG(
                            json_build_object('name', ds_skill.skill_name, 'category', ds_skill.skill_category)
                        ), '[]'::json)
                        FROM bridge_fact_skill bfs
                        JOIN dim_skill ds_skill ON bfs.skill_id = ds_skill.skill_id
                        WHERE bfs.posting_id = fp.posting_id AND ds_skill.skill_category IN ('IT/AI', 'Language')
                    ) AS matching_skills
                FROM fact_job_postings fp
                JOIN dim_jobs     dj  ON fp.job_id      = dj.job_id
                JOIN dim_company  dc  ON fp.company_id  = dc.company_id
                JOIN dim_location dl  ON fp.location_id = dl.location_id
                JOIN dim_source   dso ON fp.source_id   = dso.source_id
                LEFT JOIN dim_date dd ON fp.date_posted_id = dd.date_id
                WHERE fp.is_active = TRUE
                ORDER BY fp.posting_id DESC
                LIMIT %s
            """, (limit,))
            rows = cursor.fetchall()
            fallback = []
            for r in rows:
                r = dict(r)
                fallback.append({
                    "posting_id": r["posting_id"],
                    "job_title": r["job_title"] or "Titre Inconnu",
                    "company_name": r["company_name"] or "Confidentiel",
                    "city_name": r["location"] or "Non spécifié",
                    "source_name": r["source_name"] or "Inconnu",
                    "job_link": r["job_link"],
                    "match_score": 0.0,
                    "skill_match_count": 0,
                    "total_job_skills": 0,
                    "matching_skills": r["matching_skills"] or [],
                    "degree_match": False,
                    "location_match": False,
                    "is_saved_by_user": False,
                    "date_posted": r["date_posted"].isoformat() if r["date_posted"] else None,
                })
        return {
            "total_jobs_analyzed": len(fallback),
            "total_recommendations": len(fallback),
            "user_skill_count": 0,
            "recommendations": fallback,
            "note": "Add skills to your profile for AI-powered matching.",
        }

    result = calculate_recommendations(
        user_id=current_user["user_id"],
        degree_level=current_user.get("degree_level"),
        preferred_city=current_user.get("preferred_city"),
        limit=limit,
        min_score=min_score,
    )

    return result


@app.get("/api/jobs/all")
async def get_all_jobs(
    limit: int = Query(5000, ge=1, le=10000, description="Max results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    search: str = Query(None, description="Search by job title or company"),
    city: str = Query(None, description="Filter by city"),
    source: str = Query(None, description="Filter by source"),
    current_user: dict = Depends(get_current_user),
):
    """Browse ALL active jobs in the DW with optional search/filter."""
    with get_cursor(dict_cursor=True) as cursor:
        conditions = ["fp.is_active = TRUE"]
        params: list = []

        if search:
            conditions.append("(LOWER(dj.job_title) LIKE %s OR LOWER(dc.company_name) LIKE %s)")
            like = f"%{search.lower()}%"
            params += [like, like]
        if city:
            conditions.append("LOWER(dl.city_name) = %s")
            params.append(city.lower())
        if source:
            conditions.append("LOWER(dso.source_name) = %s")
            params.append(source.lower())

        where_clause = " AND ".join(conditions)

        # Count total matching
        cursor.execute(f"SELECT COUNT(*) AS cnt FROM fact_job_postings fp JOIN dim_jobs dj ON fp.job_id=dj.job_id JOIN dim_company dc ON fp.company_id=dc.company_id JOIN dim_location dl ON fp.location_id=dl.location_id JOIN dim_source dso ON fp.source_id=dso.source_id WHERE {where_clause}", params)
        total = cursor.fetchone()["cnt"]

        params_page = params + [limit, offset]
        cursor.execute(f"""
            SELECT
                fp.posting_id,
                dj.job_title,
                dc.company_name,
                dl.city_name,
                dso.source_name,
                fp.job_link,
                dd.full_date AS date_posted,
                (
                    SELECT COALESCE(JSON_AGG(
                        json_build_object('name', ds_skill.skill_name, 'category', ds_skill.skill_category)
                    ), '[]'::json)
                    FROM bridge_fact_skill bfs
                    JOIN dim_skill ds_skill ON bfs.skill_id = ds_skill.skill_id
                    WHERE bfs.posting_id = fp.posting_id AND ds_skill.skill_category IN ('IT/AI', 'Language')
                ) AS matching_skills
            FROM fact_job_postings fp
            JOIN dim_jobs     dj  ON fp.job_id      = dj.job_id
            JOIN dim_company  dc  ON fp.company_id  = dc.company_id
            JOIN dim_location dl  ON fp.location_id = dl.location_id
            JOIN dim_source   dso ON fp.source_id   = dso.source_id
            LEFT JOIN dim_date dd ON fp.date_posted_id = dd.date_id
            WHERE {where_clause}
            ORDER BY fp.posting_id DESC
            LIMIT %s OFFSET %s
        """, params_page)

        rows = cursor.fetchall()
        jobs = []
        for r in rows:
            r = dict(r)
            jobs.append({
                "posting_id": r["posting_id"],
                "job_title": r["job_title"] or "Titre Inconnu",
                "company_name": r["company_name"] or "Confidentiel",
                "city_name": r["city_name"] or "Non spécifié",
                "source_name": r["source_name"] or "Inconnu",
                "job_link": r["job_link"],
                "matching_skills": r["matching_skills"] or [],
                "date_posted": r["date_posted"].isoformat() if r["date_posted"] else None,
            })

    return {"jobs": jobs, "total": total, "limit": limit, "offset": offset}


@app.post("/api/jobs/save")
async def save_job(req: SaveJobRequest, current_user: dict = Depends(get_current_user)):
    """Toggle save/unsave a job recommendation."""
    toggle_save_job(
        user_id=current_user["user_id"],
        posting_id=req.posting_id,
        is_saved=req.is_saved,
    )
    return {"success": True, "posting_id": req.posting_id, "is_saved": req.is_saved}


@app.get("/api/jobs/saved")
async def get_saved(current_user: dict = Depends(get_current_user)):
    """Get all saved jobs for the authenticated user."""
    jobs = get_saved_jobs(user_id=current_user["user_id"])
    return {"saved_jobs": jobs, "total": len(jobs)}


# ─── STATS ENDPOINT (for dashboard) ──────────────────────────────────────────

@app.get("/api/stats")
async def get_stats(current_user: dict = Depends(get_current_user)):
    """Get dashboard statistics for the authenticated user."""
    user_id = current_user["user_id"]

    with get_cursor(dict_cursor=True) as cursor:
        # Total active jobs in DW
        cursor.execute("SELECT COUNT(*) AS cnt FROM fact_job_postings WHERE is_active = TRUE")
        total_jobs = cursor.fetchone()["cnt"]

        # User's skill count
        cursor.execute("SELECT COUNT(*) AS cnt FROM user_skills WHERE user_id = %s", (user_id,))
        user_skills = cursor.fetchone()["cnt"]

        # User's recommendation count
        cursor.execute("SELECT COUNT(*) AS cnt FROM user_recommendations WHERE user_id = %s", (user_id,))
        total_recs = cursor.fetchone()["cnt"]

        # User's saved jobs count
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM user_recommendations WHERE user_id = %s AND is_saved_by_user = TRUE",
            (user_id,),
        )
        saved_jobs = cursor.fetchone()["cnt"]

        # Top sources
        cursor.execute("""
            SELECT ds.source_name, COUNT(*) AS job_count
            FROM fact_job_postings fp
            JOIN dim_source ds ON fp.source_id = ds.source_id
            WHERE fp.is_active = TRUE
            GROUP BY ds.source_name
            ORDER BY job_count DESC
            LIMIT 5
        """)
        top_sources = [dict(row) for row in cursor.fetchall()]

        # Top cities
        cursor.execute("""
            SELECT dl.city_name, COUNT(*) AS job_count
            FROM fact_job_postings fp
            JOIN dim_location dl ON fp.location_id = dl.location_id
            WHERE fp.is_active = TRUE AND dl.city_name != 'Inconnu'
            GROUP BY dl.city_name
            ORDER BY job_count DESC
            LIMIT 8
        """)
        top_cities = [dict(row) for row in cursor.fetchall()]

        # Top skills in demand
        cursor.execute("""
            SELECT ds.skill_name, COUNT(*) AS demand_count
            FROM bridge_fact_skill bfs
            JOIN dim_skill ds ON bfs.skill_id = ds.skill_id
            GROUP BY ds.skill_name
            ORDER BY demand_count DESC
            LIMIT 10
        """)
        top_skills = [dict(row) for row in cursor.fetchall()]

    return {
        "total_jobs": total_jobs,
        "user_skills": user_skills,
        "total_recommendations": total_recs,
        "saved_jobs": saved_jobs,
        "top_sources": top_sources,
        "top_cities": top_cities,
        "top_skills_demand": top_skills,
    }


# ─── MAIN ENTRY POINT ────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
