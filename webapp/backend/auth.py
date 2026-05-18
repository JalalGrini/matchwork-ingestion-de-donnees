"""
Authentication module.
Handles JWT token creation/validation and password hashing with bcrypt.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from database import get_cursor
from config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Bearer token security scheme
security = HTTPBearer()


# ─── PASSWORD UTILITIES ───────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


# ─── JWT TOKEN UTILITIES ──────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token with the given payload."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT token. Raises HTTPException on failure."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        raw_sub = payload.get("sub")
        if raw_sub is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
            )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired or is invalid",
        )


# ─── USER OPERATIONS ─────────────────────────────────────────────────────────

def create_user(full_name: str, email: str, password: str, phone_number: str = None) -> dict:
    """Register a new user in the database. Returns the created user dict."""
    password_hashed = hash_password(password)

    with get_cursor(dict_cursor=True) as cursor:
        # Check if email already exists
        cursor.execute("SELECT user_id FROM app_users WHERE email = %s", (email.lower(),))
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )

        cursor.execute("""
            INSERT INTO app_users (full_name, email, phone_number, password_hash, created_at)
            VALUES (%s, %s, %s, %s, NOW())
            RETURNING user_id, full_name, email, phone_number, degree_level, 
                      field_of_study, years_of_experience, preferred_city, bio,
                      profile_completed, created_at
        """, (full_name.strip(), email.lower().strip(), phone_number, password_hashed))

        user = dict(cursor.fetchone())
        user["created_at"] = user["created_at"].isoformat() if user["created_at"] else None
        return user


def authenticate_user(email: str, password: str) -> dict:
    """Authenticate a user by email and password. Returns user dict or raises."""
    with get_cursor(dict_cursor=True) as cursor:
        cursor.execute("""
            SELECT user_id, full_name, email, phone_number, password_hash,
                   degree_level, field_of_study, years_of_experience,
                   preferred_city, bio, profile_completed, created_at
            FROM app_users
            WHERE email = %s AND is_active = TRUE
        """, (email.lower().strip(),))

        user = cursor.fetchone()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if not verify_password(password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        # Update last login
        cursor.execute(
            "UPDATE app_users SET last_login_at = NOW() WHERE user_id = %s",
            (user["user_id"],)
        )

        user_dict = dict(user)
        del user_dict["password_hash"]
        user_dict["created_at"] = user_dict["created_at"].isoformat() if user_dict["created_at"] else None
        return user_dict


def get_user_by_id(user_id: int) -> dict:
    """Fetch a user by their ID."""
    with get_cursor(dict_cursor=True) as cursor:
        cursor.execute("""
            SELECT user_id, full_name, email, phone_number,
                   degree_level, field_of_study, years_of_experience,
                   preferred_city, bio, profile_completed, created_at
            FROM app_users
            WHERE user_id = %s AND is_active = TRUE
        """, (user_id,))

        user = cursor.fetchone()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        user_dict = dict(user)
        user_dict["created_at"] = user_dict["created_at"].isoformat() if user_dict["created_at"] else None

        # Fetch user skills
        cursor.execute("""
            SELECT ds.skill_id, ds.skill_name, ds.skill_category, us.proficiency_level
            FROM user_skills us
            JOIN dim_skill ds ON us.skill_id = ds.skill_id
            WHERE us.user_id = %s
            ORDER BY ds.skill_name
        """, (user_id,))

        user_dict["skills"] = [dict(row) for row in cursor.fetchall()]
        return user_dict


# ─── DEPENDENCY: Get Current User ────────────────────────────────────────────

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """FastAPI dependency that extracts and validates the current user from the JWT token."""
    payload = decode_access_token(credentials.credentials)
    user_id = int(payload.get("sub"))
    return get_user_by_id(user_id)
