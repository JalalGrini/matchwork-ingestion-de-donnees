"""
Integration test: tests the full API flow (signup → profile → recommendations → login).
Run this while the server is running on localhost:8000.
"""
import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

import requests
import json
import time

BASE = "http://localhost:8000"
EMAIL = f"test_{int(time.time())}@matchwork.com"
PASSWORD = "SecurePass2026!"

def test_flow():
    errors = 0

    # 1. Health check
    print("=== HEALTH CHECK ===")
    r = requests.get(f"{BASE}/health")
    health = r.json()
    print(f"  Status: {health['status']} | DB: {health['database']}")
    assert health["database"] == "connected", "DB not connected!"

    # 2. Signup
    print("\n=== SIGNUP ===")
    r = requests.post(f"{BASE}/api/auth/signup", json={
        "full_name": "Test User",
        "email": EMAIL,
        "password": PASSWORD,
        "phone_number": "+212600000000"
    })
    print(f"  Status: {r.status_code}")
    assert r.status_code == 201, f"Signup failed: {r.text}"
    data = r.json()
    token = data["access_token"]
    user = data["user"]
    print(f"  User: {user['full_name']} ({user['email']})")
    print(f"  Token: {token[:30]}...")
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Get skills list
    print("\n=== SKILLS LIST ===")
    r = requests.get(f"{BASE}/api/skills?limit=10", headers=headers)
    skills_data = r.json()
    print(f"  Available skills: {skills_data['total']}")
    skill_ids = [s["skill_id"] for s in skills_data["skills"][:5]]
    skill_names = [s["skill_name"] for s in skills_data["skills"][:5]]
    print(f"  Selected: {skill_names}")

    # 4. Update profile
    print("\n=== PROFILE UPDATE ===")
    r = requests.post(f"{BASE}/api/user/profile", json={
        "degree_level": "Bac+5",
        "field_of_study": "Informatique",
        "years_of_experience": 2,
        "preferred_city": "Casablanca",
        "bio": "Data Engineer passionate about ETL pipelines",
        "skill_ids": skill_ids
    }, headers=headers)
    profile = r.json()
    print(f"  Profile completed: {profile.get('profile_completed')}")
    print(f"  Skills saved: {len(profile.get('skills', []))}")
    assert profile.get("profile_completed") == True, "Profile should be completed"
    assert len(profile.get("skills", [])) == len(skill_ids), "Skills count mismatch"

    # 5. Get profile
    print("\n=== GET PROFILE ===")
    r = requests.get(f"{BASE}/api/user/profile", headers=headers)
    p = r.json()
    print(f"  Name: {p['full_name']} | Degree: {p['degree_level']} | City: {p['preferred_city']}")
    print(f"  Skills: {[s['skill_name'] for s in p['skills']]}")

    # 6. Get recommendations
    print("\n=== RECOMMENDATIONS ===")
    r = requests.get(f"{BASE}/api/jobs/recommendations?limit=5", headers=headers)
    recs = r.json()
    print(f"  Jobs analyzed: {recs['total_jobs_analyzed']}")
    print(f"  Recommendations: {recs['total_recommendations']}")
    for rec in recs.get("recommendations", [])[:3]:
        title = rec["job_title"][:45]
        company = rec["company_name"][:20]
        score = rec["match_score"]
        skills_matched = rec["skill_match_count"]
        print(f"    [{score:5.1f}%] {title} @ {company} ({skills_matched} skills)")

    # 7. Save a job
    if recs.get("recommendations"):
        print("\n=== SAVE JOB ===")
        posting_id = recs["recommendations"][0]["posting_id"]
        r = requests.post(f"{BASE}/api/jobs/save", json={
            "posting_id": posting_id,
            "is_saved": True
        }, headers=headers)
        if r.status_code != 200:
            print(f"  Save Failed: {r.text}")
        print(f"  Saved posting {posting_id}: {r.json().get('success')}")

        # Check saved jobs
        r = requests.get(f"{BASE}/api/jobs/saved", headers=headers)
        saved = r.json()
        print(f"  Total saved: {saved['total']}")

    # 8. Dashboard stats
    print("\n=== DASHBOARD STATS ===")
    r = requests.get(f"{BASE}/api/stats", headers=headers)
    stats = r.json()
    print(f"  Total active jobs: {stats['total_jobs']}")
    print(f"  User skills: {stats['user_skills']}")
    print(f"  Recommendations: {stats['total_recommendations']}")
    print(f"  Saved jobs: {stats['saved_jobs']}")

    # 9. Login
    print("\n=== LOGIN ===")
    r = requests.post(f"{BASE}/api/auth/login", json={
        "email": EMAIL,
        "password": PASSWORD
    })
    assert r.status_code == 200, f"Login failed: {r.text}"
    login_data = r.json()
    print(f"  Login OK: {login_data['user']['full_name']}")

    # 10. Duplicate signup should fail
    print("\n=== DUPLICATE SIGNUP ===")
    r = requests.post(f"{BASE}/api/auth/signup", json={
        "full_name": "Duplicate User",
        "email": EMAIL,
        "password": "another123"
    })
    assert r.status_code == 409, "Duplicate signup should return 409"
    print(f"  Correctly rejected: {r.json()['detail']}")

    print("\n" + "=" * 50)
    print("ALL INTEGRATION TESTS PASSED!")
    print("=" * 50)


if __name__ == "__main__":
    test_flow()
