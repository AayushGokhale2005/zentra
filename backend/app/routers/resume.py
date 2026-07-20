from __future__ import annotations

import json

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import ResumeProfile, User
from app.schemas import ResumeChatRequest, ResumeChatResponse, ResumeResponse
from app.services import resume_coach, resume_latex, resume_parse, workspaces
from app.services.agent import get_user_settings, require_llm

router = APIRouter(prefix="/resume", tags=["resume"])


def _messages(row: ResumeProfile) -> list[dict]:
    raw = getattr(row, "chat_messages", None)
    return list(raw) if isinstance(raw, list) else []


def _edits(row: ResumeProfile) -> list[dict]:
    raw = getattr(row, "pending_edits", None)
    return list(raw) if isinstance(raw, list) else []


def _serialize(row: ResumeProfile) -> ResumeResponse:
    coaching = row.coaching if isinstance(row.coaching, dict) else {}
    tokens = row.tokens if isinstance(getattr(row, "tokens", None), dict) else {}
    return ResumeResponse(
        id=row.id,
        job_profile_id=row.job_profile_id,
        filename=getattr(row, "filename", None),
        raw_text=row.raw_text or "",
        draft_text=getattr(row, "draft_text", None) or row.raw_text or "",
        tokens=tokens,
        coaching=coaching,
        chat_messages=_messages(row),
        pending_edits=_edits(row),
        has_resume=bool((row.raw_text or "").strip()),
        has_pdf=resume_latex.has_pdf(row.id),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _coach(db: Session, user: User, profile, text: str, tokens: dict) -> dict:
    settings = get_user_settings(db, user.id)
    if settings is not None and settings.llm_api_key_encrypted:
        client = require_llm(db, user)
        return resume_coach.analyze_resume(client, profile=profile, resume_text=text, tokens=tokens)
    return resume_coach.heuristic_coaching(profile, text, tokens=tokens)


def _require_resume(db: Session, user: User) -> tuple:
    profile = workspaces.get_active_profile(db, user)
    if profile is None:
        raise HTTPException(status_code=400, detail="Create a workspace before using Resume Coach.")
    row = resume_coach.get_resume(db, user_id=user.id, job_profile_id=profile.id)
    if row is None or not (row.raw_text or "").strip():
        raise HTTPException(status_code=404, detail="Upload a resume first.")
    return profile, row


@router.get("", response_model=ResumeResponse)
def get_resume(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ResumeResponse:
    profile = workspaces.get_active_profile(db, user)
    if profile is None:
        raise HTTPException(status_code=400, detail="Create a workspace before using Resume Coach.")
    row = resume_coach.get_resume(db, user_id=user.id, job_profile_id=profile.id)
    if row is None:
        return ResumeResponse(
            id="",
            job_profile_id=profile.id,
            filename=None,
            raw_text="",
            draft_text="",
            tokens={},
            coaching={},
            chat_messages=[],
            pending_edits=[],
            has_resume=False,
            has_pdf=False,
        )
    return _serialize(row)


@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ResumeResponse:
    profile = workspaces.get_active_profile(db, user)
    if profile is None:
        raise HTTPException(status_code=400, detail="Create a workspace before using Resume Coach.")

    filename = file.filename or "resume.txt"
    data = await file.read()
    text = resume_parse.extract_text_from_upload(filename=filename, data=data)
    tokens = resume_parse.tokenize_resume(text, job_skills=profile.extracted_skills or [])
    coaching = _coach(db, user, profile, text, tokens)
    chat = resume_latex.seed_chat_from_coaching(
        coaching=coaching, company=profile.company or "this company", role=profile.role or "this role"
    )

    row = resume_coach.get_resume(db, user_id=user.id, job_profile_id=profile.id)
    if row is None:
        row = ResumeProfile(
            user_id=user.id,
            job_profile_id=profile.id,
            filename=filename[:255],
            raw_text=text,
            draft_text=text,
            tokens=tokens,
            coaching=coaching,
            chat_messages=chat,
            pending_edits=[],
            latex_source="",
        )
        db.add(row)
    else:
        row.filename = filename[:255]
        row.raw_text = text
        row.draft_text = text
        row.tokens = tokens
        row.coaching = coaching
        row.chat_messages = chat
        row.pending_edits = []
        row.latex_source = ""
        db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.post("/reanalyze", response_model=ResumeResponse)
def reanalyze_resume(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ResumeResponse:
    profile, row = _require_resume(db, user)
    tokens = (
        row.tokens
        if isinstance(getattr(row, "tokens", None), dict) and row.tokens
        else resume_parse.tokenize_resume(row.raw_text, job_skills=profile.extracted_skills or [])
    )
    row.tokens = tokens
    row.coaching = _coach(db, user, profile, row.raw_text, tokens)
    if not _messages(row):
        row.chat_messages = resume_latex.seed_chat_from_coaching(
            coaching=row.coaching,
            company=profile.company or "this company",
            role=profile.role or "this role",
        )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.post("/chat", response_model=ResumeChatResponse)
def chat_resume(
    body: ResumeChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ResumeChatResponse:
    profile, row = _require_resume(db, user)
    client = require_llm(db, user)

    messages = _messages(row)
    if not messages:
        messages = resume_latex.seed_chat_from_coaching(
            coaching=row.coaching if isinstance(row.coaching, dict) else {},
            company=profile.company or "this company",
            role=profile.role or "this role",
        )

    user_text = body.message.strip()
    messages.append({"role": "user", "content": user_text})

    result = resume_latex.chat_turn(client, profile=profile, resume=row, user_message=user_text)
    messages.append({"role": "assistant", "content": result["reply"]})

    if result.get("draft_patch"):
        row.draft_text = result["draft_patch"]
    row.pending_edits = result.get("pending_edits") or []
    row.chat_messages = messages[-40:]
    db.add(row)
    db.commit()
    db.refresh(row)

    return ResumeChatResponse(
        reply=result["reply"],
        messages=_messages(row),
        pending_edits=_edits(row),
        ready_to_accept=bool(result.get("ready_to_accept") or _edits(row)),
        coaching=row.coaching if isinstance(row.coaching, dict) else {},
    )


class AcceptBody(BaseModel):
    note: str = Field(default="", max_length=500)


@router.post("/accept")
def accept_resume_changes(
    body: AcceptBody | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _ = body
    profile, row = _require_resume(db, user)
    client = require_llm(db, user)
    resume_id = row.id
    job_profile_id = profile.id
    user_id = user.id
    _ = resume_id

    def stream():
        from app.database import SessionLocal
        from app.models import JobProfile

        local = SessionLocal()
        try:
            local_profile = local.get(JobProfile, job_profile_id)
            local_row = resume_coach.get_resume(local, user_id=user_id, job_profile_id=job_profile_id)
            if local_profile is None or local_row is None:
                yield json.dumps(
                    {"phase": "error", "message": "Resume session expired. Refresh and try again."}
                ) + "\n"
                return
            for line in resume_latex.accept_and_build_stream(
                local, client=client, profile=local_profile, resume=local_row
            ):
                yield line
        except Exception as exc:  # noqa: BLE001
            yield json.dumps({"phase": "error", "message": str(exc)[:1200]}) + "\n"
        finally:
            local.close()

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@router.get("/pdf")
def download_resume_pdf(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _, row = _require_resume(db, user)
    path = resume_latex.pdf_path_for(row.id)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="No PDF generated yet. Accept changes first.")
    filename = (row.filename or "resume").rsplit(".", 1)[0] + ".pdf"
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=filename,
        content_disposition_type="inline",
    )
