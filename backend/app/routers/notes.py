from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Note, User
from app.schemas import NoteCreateRequest, NoteResponse, NoteUpdateRequest
from app.services import workspaces

router = APIRouter(prefix="/notes", tags=["notes"])


def _active_workspace(db: Session, user: User):
    profile = workspaces.get_active_profile(db, user)
    if profile is None:
        raise HTTPException(status_code=400, detail="Create a workspace before taking notes.")
    return profile


@router.get("", response_model=list[NoteResponse])
def list_notes(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[Note]:
    profile = _active_workspace(db, user)
    return list(
        db.scalars(
            select(Note)
            .where(Note.user_id == user.id, Note.job_profile_id == profile.id)
            .order_by(Note.updated_at.desc())
        )
    )


@router.post("", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def create_note(
    payload: NoteCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Note:
    profile = _active_workspace(db, user)
    note = Note(
        user_id=user.id,
        job_profile_id=profile.id,
        title=payload.title.strip() or "Untitled",
        body=payload.body,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.get("/{note_id}", response_model=NoteResponse)
def get_note(note_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Note:
    note = db.get(Note, note_id)
    if note is None or note.user_id != user.id:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.put("/{note_id}", response_model=NoteResponse)
def update_note(
    note_id: str,
    payload: NoteUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Note:
    note = db.get(Note, note_id)
    if note is None or note.user_id != user.id:
        raise HTTPException(status_code=404, detail="Note not found")
    if payload.title is not None:
        note.title = payload.title.strip() or "Untitled"
    if payload.body is not None:
        note.body = payload.body
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    note = db.get(Note, note_id)
    if note is None or note.user_id != user.id:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(note)
    db.commit()
