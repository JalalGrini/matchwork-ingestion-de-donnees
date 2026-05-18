"""
Pydantic models for request/response validation.
Defines all data shapes for the API endpoints.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from datetime import datetime
import re


# ─── AUTH MODELS ──────────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150, description="User's full name")
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(..., min_length=6, max_length=128, description="Password (min 6 chars)")
    phone_number: Optional[str] = Field(None, max_length=30, description="Phone number")

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v):
        if not v.strip():
            raise ValueError("Full name cannot be empty")
        return v.strip()

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v):
        if v is not None and v.strip():
            cleaned = re.sub(r"[\s\-\(\)]", "", v.strip())
            if not re.match(r"^\+?\d{8,15}$", cleaned):
                raise ValueError("Invalid phone number format")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


# ─── PROFILE MODELS ──────────────────────────────────────────────────────────

class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    phone_number: Optional[str] = Field(None, max_length=30)
    degree_level: Optional[str] = Field(None, description="Bac, Bac+2, Bac+3, Bac+5, Doctorat, Autre")
    field_of_study: Optional[str] = Field(None, max_length=150)
    years_of_experience: Optional[int] = Field(None, ge=0, le=50)
    preferred_city: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = Field(None, max_length=2000)
    skill_ids: Optional[List[int]] = Field(None, description="List of skill IDs from dim_skill")

    @field_validator("degree_level")
    @classmethod
    def validate_degree(cls, v):
        if v is not None:
            valid = ["Bac", "Bac+2", "Bac+3", "Bac+5", "Doctorat", "Autre"]
            if v not in valid:
                raise ValueError(f"degree_level must be one of: {valid}")
        return v


class UserProfile(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone_number: Optional[str] = None
    degree_level: Optional[str] = None
    field_of_study: Optional[str] = None
    years_of_experience: int = 0
    preferred_city: Optional[str] = None
    bio: Optional[str] = None
    profile_completed: bool = False
    skills: List[dict] = []
    created_at: Optional[str] = None


# ─── SKILL MODELS ─────────────────────────────────────────────────────────────

class SkillItem(BaseModel):
    skill_id: int
    skill_name: str
    skill_category: Optional[str] = None


# ─── RECOMMENDATION MODELS ────────────────────────────────────────────────────

class JobRecommendation(BaseModel):
    recommendation_id: Optional[int] = None
    posting_id: int
    job_title: str
    company_name: str
    city_name: str
    source_name: str
    job_link: Optional[str] = None
    match_score: float
    skill_match_count: int
    total_job_skills: int
    matching_skills: List[str] = []
    degree_match: bool = False
    location_match: bool = False
    is_saved_by_user: bool = False
    date_posted: Optional[str] = None


class RecommendationResponse(BaseModel):
    total_jobs_analyzed: int
    total_recommendations: int
    user_skill_count: int
    recommendations: List[JobRecommendation]


class SaveJobRequest(BaseModel):
    posting_id: int
    is_saved: bool = True
