import os
import sys
from app.database import Base, engine, SessionLocal
from app.models import User, UserRole, Problem, ProblemStatus, TestCase
from app.security import hash_password


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        app_env = os.getenv("APP_ENV", "development")
        admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
        admin_password = os.getenv("ADMIN_PASSWORD")

        if app_env == "production" and not admin_password:
            print("ERROR: ADMIN_PASSWORD must be set in production mode.")
            sys.exit(1)

        if not admin_password:
            admin_password = "change_me_admin_password"

        # 1. Seed Admin
        admin = db.query(User).filter(User.email == admin_email).first()
        if not admin:
            admin = User(
                email=admin_email,
                full_name="Platform Admin",
                password_hash=hash_password(admin_password),
                role=UserRole.admin,
            )
            db.add(admin)
            db.commit()
            print(f"Created admin: {admin_email}")

        # 2. Demo Data (only if explicitly requested or in dev)
        if os.getenv("SEED_DEMO", "true").lower() == "true":
            # 2 Judges
            for i in range(1, 3):
                email = f"judge{i}@example.com"
                if not db.query(User).filter(User.email == email).first():
                    db.add(User(
                        email=email,
                        full_name=f"Judge {i}",
                        password_hash=hash_password("JudgePass123!"),
                        role=UserRole.judge,
                    ))

            # 10 Students
            for i in range(1, 11):
                email = f"student{i}@example.com"
                if not db.query(User).filter(User.email == email).first():
                    db.add(User(
                        email=email,
                        full_name=f"Student {i}",
                        password_hash=hash_password("StudentPass123!"),
                        role=UserRole.student,
                    ))
            db.commit()

            # Sample Problem #1 (2 public + 8 hidden test cases)
            if not db.query(Problem).filter(Problem.title == "Sum of Two Numbers").first():
                p1 = Problem(
                    title="Sum of Two Numbers",
                    statement_md="Given two integers `a` and `b`, print their sum.",
                    input_format="Two space-separated integers a and b.",
                    output_format="A single integer representing a + b.",
                    constraints="-10^9 <= a, b <= 10^9",
                    difficulty="Easy",
                    tags=["math", "basics"],
                    starter_code={
                        "python": "a, b = map(int, input().split())\nprint(a + b)",
                        "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    long long a, b;\n    cin >> a >> b;\n    cout << a + b << endl;\n    return 0;\n}",
                    },
                    reference_solution="a, b = map(int, input().split())\nprint(a + b)",
                    reference_language="python",
                    status=ProblemStatus.published,
                    created_by=admin.id,
                )
                db.add(p1)
                db.flush()

                cases = [
                    ("2 3", "5", True),
                    ("-1 5", "4", True),
                    ("0 0", "0", False),
                    ("100 200", "300", False),
                    ("-10 -20", "-30", False),
                    ("1000000000 1000000000", "2000000000", False),
                    ("-1000000000 1000000000", "0", False),
                    ("999 -999", "0", False),
                    ("42 58", "100", False),
                    ("-5 -5", "-10", False),
                ]
                for idx, (inp, exp, pub) in enumerate(cases):
                    db.add(TestCase(
                        problem_id=p1.id,
                        input_data=inp,
                        expected_output=exp,
                        is_public=pub,
                        order_index=idx,
                    ))
                db.commit()
                print("Seeded sample problem with 2 public and 8 hidden test cases.")

        print("Seeding completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()