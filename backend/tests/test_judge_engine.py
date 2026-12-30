from app.judge import compare_output, run_code_against_test_cases
from app.models import ComparisonMode


def test_compare_output_modes():
    assert compare_output("5\n", "5", ComparisonMode.ignore_trailing_ws) is True
    assert compare_output("5  \n", "5", ComparisonMode.exact) is False
    assert compare_output("1   2\n3", "1 2 3", ComparisonMode.token) is True
    assert compare_output("3.1415926", "3.1415927", ComparisonMode.float_tolerance) is True


def test_python_accepted_and_wrong_answer():
    cases = [{"id": 1, "input_data": "2 3", "expected_output": "5", "is_public": True}]

    ok = run_code_against_test_cases(
        language="python",
        code="a, b = map(int, input().split())\nprint(a + b)",
        test_cases=cases,
    )
    assert ok["verdict"] == "Accepted"
    assert ok["passed_count"] == 1

    wa = run_code_against_test_cases(
        language="python",
        code="print(999)",
        test_cases=cases,
    )
    assert wa["verdict"] == "Wrong Answer"
    assert wa["passed_count"] == 0


def test_python_runtime_error_and_tle():
    cases = [{"id": 1, "input_data": "1 2", "expected_output": "3", "is_public": True}]

    re_res = run_code_against_test_cases(
        language="python",
        code="print(1 / 0)",
        test_cases=cases,
    )
    assert re_res["verdict"] == "Runtime Error"

    tle_res = run_code_against_test_cases(
        language="python",
        code="while True:\n    pass",
        test_cases=cases,
        time_limit_ms=500,
    )
    assert tle_res["verdict"] == "Time Limit Exceeded"


def test_cpp_accepted_and_compile_error():
    cases = [{"id": 1, "input_data": "4 6", "expected_output": "10", "is_public": True}]

    ok = run_code_against_test_cases(
        language="cpp",
        code="#include <iostream>\nusing namespace std;\nint main(){int a,b;cin>>a>>b;cout<<a+b;return 0;}",
        test_cases=cases,
    )
    assert ok["verdict"] == "Accepted"

    ce = run_code_against_test_cases(
        language="cpp",
        code="int main(){ invalid_syntax }",
        test_cases=cases,
    )
    assert ce["verdict"] == "Compilation Error"