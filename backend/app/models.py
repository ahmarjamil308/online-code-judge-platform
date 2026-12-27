import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Float,
    ForeignKey, DateTime, Enum, JSON
)
from sqlalchemy.orm import relationship
from app.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    judge = "judge"
    student = "student"


class ProblemStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    archived = "archived"


class ComparisonMode(str, enum.Enum):
    exact = "exact"
    ignore_trailing_ws = "ignore_trailing_ws"
    token = "token"
    float_tolerance = "float_tolerance"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.student, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Problem(Base):
    __tablename__ = "problems"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    statement_md = Column(Text, nullable=False)
    input_format = Column(Text, default="")
    output_format = Column(Text, default="")
    constraints = Column(Text, default="")
    difficulty = Column(String(50), default="Easy")
    tags = Column(JSON, default=list)
    time_limit_ms = Column(Integer, default=2000)
    memory_limit_mb = Column(Integer, default=256)
    marks = Column(Integer, default=100)
    starter_code = Column(JSON, default=dict)  # {"python": "...", "cpp": "..."}
    reference_solution = Column(Text, default="")
    reference_language = Column(String(50), default="python")
    comparison_mode = Column(Enum(ComparisonMode), default=ComparisonMode.ignore_trailing_ws)
    status = Column(Enum(ProblemStatus), default=ProblemStatus.draft)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    test_cases = relationship("TestCase", back_populates="problem", cascade="all, delete-orphan")


class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, index=True)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)
    input_data = Column(Text, nullable=False)
    expected_output = Column(Text, nullable=False)
    is_public = Column(Boolean, default=False)
    weight = Column(Float, default=1.0)
    order_index = Column(Integer, default=0)

    problem = relationship("Problem", back_populates="test_cases")


class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    language = Column(String(50), nullable=False)
    code = Column(Text, nullable=False)
    status = Column(String(50), default="queued")  # queued, running, finished
    verdict = Column(String(50), default="Pending")
    passed_count = Column(Integer, default=0)
    total_count = Column(Integer, default=0)
    score = Column(Float, default=0.0)
    execution_time_ms = Column(Integer, default=0)
    ai_assessment = Column(JSON, nullable=True)
    flagged_for_review = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))