"""API integration tests (projects, submissions, evaluations,
comparisons, dashboard)."""

GOOD = '''"""Two Sum."""


def two_sum(nums, target):
    """Return indices of the two numbers that add up to target."""
    seen = {}
    for i, num in enumerate(nums):
        if target - num in seen:
            return [seen[target - num], i]
        seen[num] = i
    return []
'''

FLAWED = "def two_sum(nums, target):\n    return []\n"

TEST_CODE = (
    "def test_basic():\n"
    "    from submission import two_sum\n"
    "    assert two_sum([2, 7, 11, 15], 9) == [0, 1]\n"
)


def _add_test_case(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/test-cases",
        json={"project_id": project_id, "name": "test_basic", "code": TEST_CODE},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _submit(client, project_id, model, code):
    response = client.post(
        "/api/submissions",
        json={
            "project_id": project_id,
            "model_name": model,
            "language": "python",
            "code": code,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_health_endpoint(client):
    assert client.get("/health").json()["status"] == "ok"


def test_create_and_list_projects(client):
    response = client.post(
        "/api/projects",
        json={"name": "Demo", "description": "d", "language": "python"},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Demo"
    assert len(client.get("/api/projects").json()) == 1


def test_full_evaluation_flow(client, project_id):
    _add_test_case(client, project_id)
    submission_id = _submit(client, project_id, "gpt-4o", GOOD)

    response = client.post(f"/api/submissions/{submission_id}/evaluate")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["correctness_score"] == 100.0
    assert body["overall_score"] > 80
    assert len(body["test_results"]) == 1
    assert body["test_results"][0]["passed"] is True
    assert body["report_summary"]

    # Detail endpoint returns the same evaluation.
    detail = client.get(f"/api/evaluations/{body['id']}").json()
    assert detail["id"] == body["id"]

    # History endpoint lists it.
    history = client.get("/api/evaluations").json()
    assert len(history) == 1


def test_failed_submission_scores_lower(client, project_id):
    _add_test_case(client, project_id)
    submission_id = _submit(client, project_id, "mock-model", FLAWED)
    body = client.post(
        f"/api/submissions/{submission_id}/evaluate"
    ).json()
    assert body["correctness_score"] == 0.0
    assert body["overall_score"] < 80


def test_comparison_picks_winner(client, project_id):
    _add_test_case(client, project_id)
    good_id = _submit(client, project_id, "gpt-4o", GOOD)
    bad_id = _submit(client, project_id, "mock-model", FLAWED)
    client.post(f"/api/submissions/{good_id}/evaluate")
    client.post(f"/api/submissions/{bad_id}/evaluate")

    response = client.post(
        "/api/comparisons",
        json={
            "project_id": project_id,
            "submission_a_id": good_id,
            "submission_b_id": bad_id,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["winner_submission_id"] == good_id
    assert "gpt-4o" in body["summary"]


def test_comparison_requires_evaluations(client, project_id):
    good_id = _submit(client, project_id, "gpt-4o", GOOD)
    bad_id = _submit(client, project_id, "mock-model", FLAWED)
    response = client.post(
        "/api/comparisons",
        json={
            "project_id": project_id,
            "submission_a_id": good_id,
            "submission_b_id": bad_id,
        },
    )
    assert response.status_code == 400


def test_dashboard_stats(client, project_id):
    _add_test_case(client, project_id)
    submission_id = _submit(client, project_id, "gpt-4o", GOOD)
    client.post(f"/api/submissions/{submission_id}/evaluate")
    stats = client.get("/api/dashboard/stats").json()
    assert stats["total_evaluations"] == 1
    assert stats["completed_evaluations"] == 1
    assert stats["success_rate"] == 100.0
    assert stats["total_projects"] == 1
    assert stats["total_submissions"] == 1


def test_wrong_api_key_is_rejected(client):
    response = client.get(
        "/api/projects", headers={"X-API-Key": "wrong-key"}
    )
    assert response.status_code == 401
