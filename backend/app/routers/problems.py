from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Problem, TestCase, ProblemStatus, User, UserRole
from app.schemas import ProblemStudentOut, ProblemCreate, PublicTestCaseOut
from app.deps import get_current_user, require_roles

router = APIRouter(prefix="/problems", tags=["problems"])


@router.get("", response_model=list[ProblemStudentOut])
def list_problems(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Problem)
    if current_user.role == UserRole.student:
        query = query.filter(Problem.status == ProblemStatus.published)

    problems = query.order_by(Problem.id.asc()).all()
    result = []
    for p in problems:
        public_cases = [
            PublicTestCaseOut.model_validate(tc)
            for tc in sorted(p.test_cases, key=lambda x: x.order_index)
            if tc.is_public
        ]
        result.append(
            ProblemStudentOut(
                id=p.id,
                title=p.title,
                statement_md=p.statement_md,
                input_format=p.input_format,
                output_format=p.output_format,
                constraints=p.constraints,
                difficulty=p.difficulty,
                tags=p.tags or [],
                time_limit_ms=p.time_limit_ms,
                memory_limit_mb=p.memory_limit_mb,
                marks=p.marks,
                starter_code=p.starter_code or {},
                public_test_cases=public_cases,
            )
        )
    return result


@router.get("/{problem_id}", response_model=ProblemStudentOut)
def get_problem(
    problem_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    p = db.query(Problem).filter(Problem.id == problem_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Problem not found")

    if current_user.role == UserRole.student and p.status != ProblemStatus.published:
        raise HTTPException(status_code=404, detail="Problem not found")

    # Strictly return ONLY public test cases to student-facing endpoint
    public_cases = [
        PublicTestCaseOut.model_validate(tc)
        for tc in sorted(p.test_cases, key=lambda x: x.order_index)
        if tc.is_public
    ]
    return ProblemStudentOut(
        id=p.id,
        title=p.title,
        statement_md=p.statement_md,
        input_format=p.input_format,
        output_format=p.output_format,
        constraints=p.constraints,
        difficulty=p.difficulty,
        tags=p.tags or [],
        time_limit_ms=p.time_limit_ms,
        memory_limit_mb=p.memory_limit_mb,
        marks=p.marks,
        starter_code=p.starter_code or {},
        public_test_cases=public_cases,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_problem(
    payload: ProblemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.admin, UserRole.judge)),
):
    p = Problem(
        **payload.model_dump(),
        created_by=current_user.id,
        status=ProblemStatus.draft,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"id": p.id, "title": p.title, "status": p.status.value}