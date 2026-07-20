from datetime import date, timedelta


def test_signup_and_signin(client):
    signup = client.post(
        "/auth/signup",
        json={"name": "Aayush", "email": "aayush@zentra.dev", "password": "password123"},
    )
    assert signup.status_code == 201
    assert signup.json()["user"]["email"] == "aayush@zentra.dev"
    assert signup.json()["access_token"]

    signin = client.post(
        "/auth/signin",
        json={"email": "aayush@zentra.dev", "password": "password123"},
    )
    assert signin.status_code == 200
    assert signin.json()["user"]["name"] == "Aayush"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {signin.json()['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "aayush@zentra.dev"


def test_onboarding_to_lesson_completion(client, auth_headers):
    job = client.post(
        "/jobs/analyze",
        headers=auth_headers,
        json={
            "company": "ExampleCo",
            "role": "Backend Engineer",
            "interview_date": str(date.today() + timedelta(days=10)),
            "job_description": "Design distributed systems with Python, SQL, Docker and strong algorithms skills.",
        },
    )
    assert job.status_code == 201
    assert "Python" in job.json()["extracted_skills"]

    plan = client.post(
        "/plan/create",
        headers=auth_headers,
        json={"job_profile_id": job.json()["id"], "daily_minutes": 45},
    )
    assert plan.status_code == 201
    body = plan.json()
    assert body["strategy"] == "curriculum"
    assert body["nodes"][0]["status"] == "active"

    node_id = body["nodes"][0]["id"]
    started = client.post("/lesson/start", headers=auth_headers, json={"learning_node_id": node_id})
    assert started.status_code == 200
    completed = client.post(
        "/lesson/complete",
        headers=auth_headers,
        json={"learning_node_id": node_id, "accuracy": 90},
    )
    assert completed.status_code == 200
    assert completed.json()["earned_xp"] == 56

    dashboard = client.get("/dashboard", headers=auth_headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["total_xp"] == 56
    assert dashboard.json()["has_profile"] is True


def test_plan_cannot_access_another_users_profile(client):
    creator = client.post(
        "/auth/signup",
        json={"name": "Creator", "email": "creator@example.com", "password": "password123"},
    )
    intruder = client.post(
        "/auth/signup",
        json={"name": "Intruder", "email": "intruder@example.com", "password": "password123"},
    )
    creator_headers = {"Authorization": f"Bearer {creator.json()['access_token']}"}
    intruder_headers = {"Authorization": f"Bearer {intruder.json()['access_token']}"}

    job = client.post(
        "/jobs/analyze",
        headers=creator_headers,
        json={
            "company": "ExampleCo",
            "role": "Engineer",
            "interview_date": str(date.today() + timedelta(days=3)),
            "job_description": "Build scalable Python systems with algorithms and data structures.",
        },
    )
    denied = client.post(
        "/plan/create",
        headers=intruder_headers,
        json={"job_profile_id": job.json()["id"]},
    )
    assert denied.status_code == 404


def test_workspace_list_and_activate(client, auth_headers):
    first = client.post(
        "/jobs/analyze",
        headers=auth_headers,
        json={
            "company": "Alpha",
            "role": "Backend",
            "interview_date": str(date.today() + timedelta(days=10)),
            "job_description": "Build APIs with Python, SQL, Docker and algorithms for distributed systems.",
        },
    )
    second = client.post(
        "/jobs/analyze",
        headers=auth_headers,
        json={
            "company": "Beta",
            "role": "Frontend",
            "interview_date": str(date.today() + timedelta(days=20)),
            "job_description": "Ship React interfaces with TypeScript, accessibility, and strong product sense.",
        },
    )
    assert first.status_code == 201
    assert second.status_code == 201

    listed = client.get("/jobs", headers=auth_headers)
    assert listed.status_code == 200
    body = listed.json()
    assert len(body["workspaces"]) == 2
    assert body["active_id"] == second.json()["id"]

    activated = client.post(f"/jobs/{first.json()['id']}/activate", headers=auth_headers)
    assert activated.status_code == 200
    assert activated.json()["is_active"] is True

    dash = client.get("/dashboard", headers=auth_headers)
    assert dash.status_code == 200
    assert dash.json()["company"] == "Alpha"
    assert dash.json()["job_profile_id"] == first.json()["id"]
    assert dash.json()["workspace_count"] == 2


def test_dashboard_requires_auth(client):
    response = client.get("/dashboard")
    assert response.status_code == 401


def test_settings_save_and_mask_keys(client, auth_headers):
    saved = client.put(
        "/settings",
        headers=auth_headers,
        json={
            "llm_base_url": "https://api.openai.com/v1",
            "llm_model": "gpt-4o-mini",
            "llm_api_key": "sk-test-secret-key-123456",
            "elevenlabs_api_key": "el-test-secret-key-123456",
            "elevenlabs_voice_id": "JBFqnCBsd6RMkjVDRZzb",
        },
    )
    assert saved.status_code == 200
    body = saved.json()
    assert body["llm_api_key_set"] is True
    assert body["elevenlabs_api_key_set"] is True
    assert "sk-t" in body["llm_api_key_masked"]
    assert body["llm_api_key_masked"] != "sk-test-secret-key-123456"

    cleared = client.put("/settings", headers=auth_headers, json={"clear_llm_api_key": True})
    assert cleared.status_code == 200
    assert cleared.json()["llm_api_key_set"] is False
