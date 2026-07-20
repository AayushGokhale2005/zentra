from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import StudySession, User
from app.schemas import LeaderboardEntry, LeaderboardResponse

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("", response_model=LeaderboardResponse)
def get_leaderboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> LeaderboardResponse:
    """Rank learners by completed-study XP across all Zentra workspaces."""
    rows = db.execute(
        select(
            User.id,
            User.name,
            func.coalesce(func.sum(StudySession.earned_xp), 0).label("total_xp"),
            func.count(StudySession.id).label("lessons_completed"),
        )
        .outerjoin(StudySession, (StudySession.user_id == User.id) & (StudySession.status == "completed"))
        .group_by(User.id, User.name)
        .order_by(func.coalesce(func.sum(StudySession.earned_xp), 0).desc(), func.count(StudySession.id).desc(), User.name.asc())
    ).all()
    entries = [
        LeaderboardEntry(rank=index, name=row.name, total_xp=int(row.total_xp or 0), lessons_completed=int(row.lessons_completed or 0), is_current_user=row.id == user.id)
        for index, row in enumerate(rows[:25], start=1)
    ]
    current_rank = next((index for index, row in enumerate(rows, start=1) if row.id == user.id), None)
    return LeaderboardResponse(entries=entries, current_user_rank=current_rank)
