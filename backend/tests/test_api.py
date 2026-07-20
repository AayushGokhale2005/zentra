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


def test_dashboard_requires_auth(client):
    response = client.get("/dashboard")
    assert response.status_code == 401
