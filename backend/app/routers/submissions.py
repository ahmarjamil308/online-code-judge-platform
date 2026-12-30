import json
import os
import redis
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Submission, Problem, ProblemStatus, User, UserRole
from app.deps import get_current_user

router = APIRouter(prefix="/submissions", tags=["submissions"])

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
QUEUE_NAME = "submissions_queue"


class SubmissionCreate(BaseModel):
    problem_id: int
    language: str  # "python" or "cpp"
    code: str


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def create_submission(
    payload: SubmissionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.language not in ("python", "cpp"):
        raise HTTPException(status_code=400, detail="Supported languages: python, cpp")

    problem = db.query(Problem).filter(Problem.id == payload.problem_id).first()
    if not problem or (
        current_user.role == UserRole.student and problem.status != ProblemStatus.published
    ):
        raise HTTPException(status_code=404, detail="Problem not found")

    sub = Submission(
        problem_id=problem.id,
        user_id=current_user.id,
        language=payload.language,
        code=payload.code,
        status="queued",
        verdict="Pending",
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    r = redis.from_url(REDIS_URL)
    r.rpush(QUEUE_NAME, json.dumps({"submission_id": sub.id}))

    return {"id": sub.id, "status": sub.status, "verdict": sub.verdict}


@router.get("/{submission_id}")
def get_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sub = db.query(Submission).filter(Submission.id == submission_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")

    if current_user.role == UserRole.student and sub.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to view this submission")

    return {
        "id": sub.id,
        "problem_id": sub.problem_id,
        "language": sub.language,
        "status": sub.status,
        "verdict": sub.verdict,
        "passed_count": sub.passed_count,
        "total_count": sub.total_count,
        "score": sub.score,
        "execution_time_ms": sub.execution_time_ms,
        "ai_assessment": sub.ai_assessment,
        "flagged_for_review": sub.flagged_for_review,
    }