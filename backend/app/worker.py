import json
import os
import time
import redis
from app.database import SessionLocal
from app.models import Submission, Problem
from app.judge import run_code_against_test_cases

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
QUEUE_NAME = "submissions_queue"


def process_submission(submission_id: int):
    db = SessionLocal()
    try:
        sub = db.query(Submission).filter(Submission.id == submission_id).first()
        if not sub:
            return

        sub.status = "running"
        db.commit()

        problem = db.query(Problem).filter(Problem.id == sub.problem_id).first()
        if not problem:
            sub.status = "finished"
            sub.verdict = "Internal Error"
            db.commit()
            return

        test_cases = [
            {
                "id": tc.id,
                "input_data": tc.input_data,
                "expected_output": tc.expected_output,
                "is_public": tc.is_public,
            }
            for tc in sorted(problem.test_cases, key=lambda x: x.order_index)
        ]

        result = run_code_against_test_cases(
            language=sub.language,
            code=sub.code,
            test_cases=test_cases,
            time_limit_ms=problem.time_limit_ms,
            comparison_mode=problem.comparison_mode,
        )

        sub.status = "finished"
        sub.verdict = result["verdict"]
        sub.passed_count = result["passed_count"]
        sub.total_count = result["total_count"]
        sub.execution_time_ms = result["execution_time_ms"]

        if sub.total_count > 0:
            sub.score = round((sub.passed_count / sub.total_count) * problem.marks, 2)
        else:
            sub.score = 0.0

        db.commit()
        print(f"[Worker] Submission #{submission_id} -> {sub.verdict} ({sub.passed_count}/{sub.total_count})")
    except Exception as e:
        print(f"[Worker] Error processing submission #{submission_id}: {e}")
        db.rollback()
    finally:
        db.close()


def main():
    r = redis.from_url(REDIS_URL)
    print(f"[Worker] Listening on Redis queue '{QUEUE_NAME}'...")
    while True:
        try:
            item = r.blpop(QUEUE_NAME, timeout=5)
            if item:
                _, raw = item
                payload = json.loads(raw)
                process_submission(payload["submission_id"])
        except Exception as e:
            print(f"[Worker] Loop error: {e}")
            time.sleep(2)


if __name__ == "__main__":
    main()