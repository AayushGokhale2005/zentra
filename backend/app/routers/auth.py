import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.config import get_settings
from app.models import User
from app.schemas import AuthResponse, SignInRequest, SignUpRequest, SupabaseAuthRequest, UserResponse
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignUpRequest, db: Session = Depends(get_db)) -> AuthResponse:
    email = payload.email.lower().strip()
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse(id=user.id, name=user.name, email=user.email),
    )


@router.post("/signin", response_model=AuthResponse)
def signin(payload: SignInRequest, db: Session = Depends(get_db)) -> AuthResponse:
    email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse(id=user.id, name=user.name, email=user.email),
    )


@router.post("/supabase", response_model=AuthResponse)
def sign_in_with_supabase(payload: SupabaseAuthRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Validate a Supabase session server-side, then mint a Zentra API token."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured yet")
    try:
        response = httpx.get(
            f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
            headers={"Authorization": f"Bearer {payload.access_token}", "apikey": settings.supabase_anon_key},
            timeout=10.0,
        )
        response.raise_for_status()
        identity = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unable to verify Google sign-in") from exc
    email = str(identity.get("email") or "").lower().strip()
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google account does not include an email address")
    metadata = identity.get("user_metadata") or {}
    name = str(metadata.get("full_name") or metadata.get("name") or email.split("@", 1)[0]).strip()[:120]
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(name=name or "Zentra learner", email=email, password_hash="supabase-oauth")
        db.add(user)
        db.commit()
        db.refresh(user)
    return AuthResponse(access_token=create_access_token(user.id), user=UserResponse(id=user.id, name=user.name, email=user.email))


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(id=user.id, name=user.name, email=user.email)
