import os
import subprocess
import tempfile
import time
from app.models import ComparisonMode

MAX_OUTPUT_BYTES = 1024 * 64  # 64 KB output limit


def compare_output(actual: str, expected: str, mode: ComparisonMode) -> bool:
    if mode == ComparisonMode.exact:
        return actual == expected

    if mode == ComparisonMode.ignore_trailing_ws:
        act_lines = [line.rstrip() for line in actual.replace("\r\n", "\n").rstrip("\n").split("\n")]
        exp_lines = [line.rstrip() for line in expected.replace("\r\n", "\n").rstrip("\n").split("\n")]
        return act_lines == exp_lines

    if mode == ComparisonMode.token:
        return actual.split() == expected.split()

    if mode == ComparisonMode.float_tolerance:
        act_tokens = actual.split()
        exp_tokens = expected.split()
        if len(act_tokens) != len(exp_tokens):
            return False
        for a, e in zip(act_tokens, exp_tokens):
            try:
                if abs(float(a) - float(e)) > 1e-6:
                    return False
            except ValueError:
                if a != e:
                    return False
        return True

    return actual.strip() == expected.strip()


def run_code_against_test_cases(
    language: str,
    code: str,
    test_cases: list[dict],
    time_limit_ms: int = 2000,
    comparison_mode: ComparisonMode = ComparisonMode.ignore_trailing_ws,
) -> dict:
    time_limit_sec = max(0.5, time_limit_ms / 1000.0)
    passed = 0
    total = len(test_cases)
    overall_verdict = "Accepted"
    max_time_ms = 0
    error_message = ""
    per_test = []

    with tempfile.TemporaryDirectory() as tmpdir:
        # 1. Write & compile if needed
        if language == "python":
            src = os.path.join(tmpdir, "main.py")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)
            cmd = ["python3", src]

        elif language == "cpp":
            src = os.path.join(tmpdir, "main.cpp")
            exe = os.path.join(tmpdir, "main.out")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)
            try:
                comp = subprocess.run(
                    ["g++", "-O2", src, "-o", exe],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
            except subprocess.TimeoutExpired:
                return {
                    "verdict": "Compilation Error",
                    "passed_count": 0,
                    "total_count": total,
                    "execution_time_ms": 0,
                    "error_message": "Compilation timed out",
                    "per_test": [],
                }
            if comp.returncode != 0:
                return {
                    "verdict": "Compilation Error",
                    "passed_count": 0,
                    "total_count": total,
                    "execution_time_ms": 0,
                    "error_message": comp.stderr[:1000],
                    "per_test": [],
                }
            cmd = [exe]
        else:
            return {
                "verdict": "Internal Error",
                "passed_count": 0,
                "total_count": total,
                "execution_time_ms": 0,
                "error_message": f"Unsupported language: {language}",
                "per_test": [],
            }

        # 2. Execute against each test case via stdin
        for tc in test_cases:
            start = time.perf_counter()
            try:
                proc = subprocess.run(
                    cmd,
                    input=tc["input_data"],
                    capture_output=True,
                    text=True,
                    timeout=time_limit_sec,
                    cwd=tmpdir,
                )
                elapsed_ms = int((time.perf_counter() - start) * 1000)
                max_time_ms = max(max_time_ms, elapsed_ms)

                if len(proc.stdout.encode("utf-8")) > MAX_OUTPUT_BYTES:
                    verdict = "Output Limit Exceeded"
                elif proc.returncode != 0:
                    verdict = "Runtime Error"
                    error_message = proc.stderr[:500]
                elif compare_output(proc.stdout, tc["expected_output"], comparison_mode):
                    verdict = "Accepted"
                    passed += 1
                else:
                    verdict = "Wrong Answer"

            except subprocess.TimeoutExpired:
                elapsed_ms = time_limit_ms
                max_time_ms = max(max_time_ms, elapsed_ms)
                verdict = "Time Limit Exceeded"

            if verdict != "Accepted" and overall_verdict == "Accepted":
                overall_verdict = verdict

            per_test.append({
                "test_case_id": tc["id"],
                "is_public": tc["is_public"],
                "verdict": verdict,
                "time_ms": elapsed_ms,
            })

    return {
        "verdict": overall_verdict,
        "passed_count": passed,
        "total_count": total,
        "execution_time_ms": max_time_ms,
        "error_message": error_message,
        "per_test": per_test,
    }