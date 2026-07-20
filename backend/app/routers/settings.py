from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, UserSettings
from app.schemas import SettingsResponse, SettingsUpdateRequest
from app.services.llm_providers import (
    DEFAULT_LLM_BASE_URL,
    DEFAULT_LLM_MODEL,
    DEFAULT_VOICE,
    LLM_PROVIDERS,
    provider_id_for_base_url,
)
from app.services.secrets import decrypt_secret, encrypt_secret, mask_secret

router = APIRouter(prefix="/settings", tags=["settings"])


def _response(row: UserSettings) -> SettingsResponse:
    llm_key = decrypt_secret(row.llm_api_key_encrypted) if row.llm_api_key_encrypted else None
    eleven_key = decrypt_secret(row.elevenlabs_api_key_encrypted) if row.elevenlabs_api_key_encrypted else None
    base_url = row.llm_base_url or DEFAULT_LLM_BASE_URL
    return SettingsResponse(
        llm_base_url=base_url,
        llm_model=row.llm_model or DEFAULT_LLM_MODEL,
        llm_api_key_set=bool(row.llm_api_key_encrypted),
        llm_api_key_masked=mask_secret(llm_key),
        elevenlabs_api_key_set=bool(row.elevenlabs_api_key_encrypted),
        elevenlabs_api_key_masked=mask_secret(eleven_key),
        elevenlabs_voice_id=row.elevenlabs_voice_id or DEFAULT_VOICE,
        provider_id=provider_id_for_base_url(base_url),
        providers=LLM_PROVIDERS,
        provider_hint="Default is OpenAI. You can switch to any OpenAI-compatible /v1 provider.",
    )


def _get_or_create(db: Session, user: User) -> UserSettings:
    row = db.get(UserSettings, user.id)
    if row is None:
        row = UserSettings(
            user_id=user.id,
            llm_base_url=DEFAULT_LLM_BASE_URL,
            llm_model=DEFAULT_LLM_MODEL,
            elevenlabs_voice_id=DEFAULT_VOICE,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


@router.get("", response_model=SettingsResponse)
def read_settings(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> SettingsResponse:
    return _response(_get_or_create(db, user))


@router.put("", response_model=SettingsResponse)
def update_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SettingsResponse:
    row = _get_or_create(db, user)
    if payload.llm_base_url is not None:
        row.llm_base_url = payload.llm_base_url.strip().rstrip("/") or DEFAULT_LLM_BASE_URL
    if payload.llm_model is not None:
        row.llm_model = payload.llm_model.strip() or DEFAULT_LLM_MODEL
    if payload.clear_llm_api_key:
        row.llm_api_key_encrypted = None
    elif payload.llm_api_key:
        row.llm_api_key_encrypted = encrypt_secret(payload.llm_api_key.strip())
    if payload.clear_elevenlabs_api_key:
        row.elevenlabs_api_key_encrypted = None
    elif payload.elevenlabs_api_key:
        row.elevenlabs_api_key_encrypted = encrypt_secret(payload.elevenlabs_api_key.strip())
    if payload.elevenlabs_voice_id is not None:
        row.elevenlabs_voice_id = payload.elevenlabs_voice_id.strip() or DEFAULT_VOICE
    db.commit()
    db.refresh(row)
    return _response(row)
