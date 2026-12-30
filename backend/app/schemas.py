from pydantic import BaseModel, EmailStr
from typing import Optional
from app.models import UserRole, ProblemStatus, ComparisonMode


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool

    class Config:
        from_attributes = True


class PublicTestCaseOut(BaseModel):
    id: int
    input_data: str
    expected_output: str
    order_index: int

    class Config:
        from_attributes = True


class ProblemStudentOut(BaseModel):
    id: int
    title: str
    statement_md: str
    input_format: str
    output_format: str
    constraints: str
    difficulty: str
    tags: list[str]
    time_limit_ms: int
    memory_limit_mb: int
    marks: int
    starter_code: dict
    public_test_cases: list[PublicTestCaseOut] = []

    class Config:
        from_attributes = True


class ProblemCreate(BaseModel):
    title: str
    statement_md: str
    input_format: str = ""
    output_format: str = ""
    constraints: str = ""
    difficulty: str = "Easy"
    tags: list[str] = []
    time_limit_ms: int = 2000
    memory_limit_mb: int = 256
    marks: int = 100
    starter_code: dict = {}
    reference_solution: str = ""
    reference_language: str = "python"
    comparison_mode: ComparisonMode = ComparisonMode.ignore_trailing_ws