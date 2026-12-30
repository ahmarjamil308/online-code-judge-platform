from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_hidden_test_cases_never_leak_to_student():
    # Login as seeded student
    login_res = client.post(
        "/auth/login",
        json={"email": "student1@example.com", "password": "StudentPass123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch problem details
    res = client.get("/problems/1", headers=headers)
    assert res.status_code == 200
    body_text = res.text

    # Only 2 public test cases should be returned
    data = res.json()
    assert len(data["public_test_cases"]) == 2

    # Hidden test case values from seed.py must NEVER appear
    hidden_values = ["1000000000 1000000000", "2000000000", "999 -999", "42 58"]
    for secret in hidden_values:
        assert secret not in body_text