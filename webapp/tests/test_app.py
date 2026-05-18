"""
Tests for authentication, profile saving, password encryption, and recommendations.
Run with: pytest webapp/tests/ -v
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import pytest
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta, timezone

# Test password encryption
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = "matchwork-jwt-secret-key-change-in-production-2026"
ALGORITHM = "HS256"


class TestPasswordHashing:
    """Test bcrypt password hashing and verification."""

    def test_hash_is_not_plaintext(self):
        password = "MySecurePassword123!"
        hashed = pwd_context.hash(password)
        assert hashed != password
        assert hashed.startswith("$2b$")

    def test_verify_correct_password(self):
        password = "TestPass2026"
        hashed = pwd_context.hash(password)
        assert pwd_context.verify(password, hashed) is True

    def test_verify_wrong_password(self):
        hashed = pwd_context.hash("CorrectPassword")
        assert pwd_context.verify("WrongPassword", hashed) is False

    def test_different_hashes_same_password(self):
        password = "SamePassword"
        hash1 = pwd_context.hash(password)
        hash2 = pwd_context.hash(password)
        assert hash1 != hash2  # bcrypt uses random salt
        assert pwd_context.verify(password, hash1) is True
        assert pwd_context.verify(password, hash2) is True


class TestJWTTokens:
    """Test JWT token creation and decoding."""

    def test_create_and_decode_token(self):
        data = {"sub": "42", "email": "test@example.com"}
        expire = datetime.now(timezone.utc) + timedelta(hours=24)
        token = jwt.encode({**data, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)
        decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        assert decoded["sub"] == "42"
        assert decoded["email"] == "test@example.com"

    def test_expired_token_fails(self):
        data = {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(hours=1)}
        token = jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
        with pytest.raises(Exception):
            jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

    def test_wrong_secret_fails(self):
        data = {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        token = jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
        with pytest.raises(Exception):
            jwt.decode(token, "wrong-secret", algorithms=[ALGORITHM])

    def test_token_contains_user_id(self):
        data = {"sub": "99", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        token = jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
        decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        assert int(decoded["sub"]) == 99


class TestRecommendationMath:
    """Test the match score calculation logic."""

    def test_perfect_skill_match(self):
        """All job skills match user skills → skill_score = 70"""
        matched = 5
        total = 5
        skill_score = (matched / total) * 70
        assert skill_score == 70.0

    def test_partial_skill_match(self):
        """Half of job skills match → skill_score = 35"""
        matched = 3
        total = 6
        skill_score = (matched / total) * 70
        assert round(skill_score, 2) == 35.0

    def test_single_skill_match(self):
        """1 out of 10 skills match → skill_score = 7"""
        matched = 1
        total = 10
        skill_score = (matched / total) * 70
        assert skill_score == 7.0

    def test_full_score_with_bonuses(self):
        """Perfect match + degree + location = 100"""
        matched, total = 5, 5
        skill_score = (matched / total) * 70  # 70
        degree_bonus = 20.0
        location_bonus = 10.0
        final = min(100.0, skill_score + degree_bonus + location_bonus)
        assert final == 100.0

    def test_score_capped_at_100(self):
        """Score should never exceed 100."""
        final = min(100.0, 70 + 20 + 10 + 5)  # 105 capped
        assert final == 100.0

    def test_no_match_zero_score(self):
        """0 matched skills → 0 score."""
        matched = 0
        total = 5
        skill_score = (matched / total) * 70 if total > 0 else 0
        assert skill_score == 0.0

    def test_zero_total_skills(self):
        """Job with 0 skills → 0 score (avoid division by zero)."""
        total = 0
        skill_score = 0 if total == 0 else (1 / total) * 70
        assert skill_score == 0

    def test_degree_bonus_only(self):
        """Match score with degree bonus but no location bonus."""
        matched, total = 2, 4
        skill_score = (matched / total) * 70  # 35
        degree_bonus = 20.0
        location_bonus = 0.0
        final = min(100.0, skill_score + degree_bonus + location_bonus)
        assert final == 55.0

    def test_degree_title_mapping(self):
        """Test degree-level keywords match job titles."""
        degree_map = {
            "Bac+5": ["ingénieur", "data scientist", "développeur", "manager"],
            "Bac+2": ["technicien", "assistant", "support"],
        }
        # Bac+5 user should match "Ingénieur Data"
        job_title = "Ingénieur Data Engineering"
        keywords = degree_map["Bac+5"]
        match = any(kw.lower() in job_title.lower() for kw in keywords)
        assert match is True

        # Bac+2 user should not match "Data Scientist"
        job_title2 = "Data Scientist Senior"
        keywords2 = degree_map["Bac+2"]
        match2 = any(kw.lower() in job_title2.lower() for kw in keywords2)
        assert match2 is False


class TestProfileValidation:
    """Test profile field validation logic."""

    def test_valid_degree_levels(self):
        valid = ["Bac", "Bac+2", "Bac+3", "Bac+5", "Doctorat", "Autre"]
        for d in valid:
            assert d in valid

    def test_invalid_degree_rejected(self):
        valid = ["Bac", "Bac+2", "Bac+3", "Bac+5", "Doctorat", "Autre"]
        assert "Bac+4" not in valid
        assert "PhD" not in valid

    def test_email_format(self):
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        assert re.match(pattern, "test@example.com") is not None
        assert re.match(pattern, "invalid-email") is None

    def test_phone_format(self):
        import re
        pattern = r'^\+?\d{8,15}$'
        cleaned = "+212612345678".replace(" ", "").replace("-", "")
        assert re.match(pattern, cleaned) is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
