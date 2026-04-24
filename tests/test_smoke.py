from __future__ import annotations


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_journal_stats_flow(client):
    r = client.post(
        "/auth/register",
        json={"name": "Py Test", "email": "pytest_user@example.com", "password": "pytest-pass-12"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    j = client.post("/journal", headers=h, json={"text": "I feel stressed but I am trying."})
    assert j.status_code == 200
    body = j.json()
    assert "entry" in body
    assert body["entry"]["primary_emotion"]
    assert body["entry"]["sentiment_score"] == body["entry"]["polarity"]

    s = client.get("/journal/stats", headers=h)
    assert s.status_code == 200
    assert s.json()["entry_count"] >= 1


def test_sentiment_public(client):
    r = client.post("/sentiment", json={"text": "I am happy and grateful today."})
    assert r.status_code == 200
    assert "polarity" in r.json()


def test_spiritual_chat_includes_sentiment(client):
    r = client.post("/spiritual/chat", json={"message": "I feel grateful and at peace today."})
    assert r.status_code == 200
    body = r.json()
    assert "polarity" in body and "primary_emotion" in body and "emotions" in body


def test_wellness_profile_worksheet_suggestions_and_music_profile(client):
    reg = client.post(
        "/auth/register",
        json={"name": "Wellness User", "email": "wellness_user@example.com", "password": "pytest-pass-12"},
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    empty = client.get("/sentiment/profile", headers=h)
    assert empty.status_code == 200
    assert empty.json()["sources"] == []

    client.post("/journal", headers=h, json={"text": "I am so anxious and my chest feels tight."})
    prof = client.get("/sentiment/profile", headers=h)
    assert prof.status_code == 200
    assert len(prof.json()["sources"]) >= 1

    client.post("/worksheets/seed", headers=h)
    sug = client.get("/worksheets/suggestions", headers=h)
    assert sug.status_code == 200
    data = sug.json()
    assert isinstance(data, list) and len(data) >= 1
    assert all("slug" in x and "reason" in x for x in data)

    music = client.post("/music/recommend/from-profile", headers=h, json={})
    assert music.status_code == 200
    assert music.json().get("tracks")


def test_insights_endpoint(client):
    reg = client.post(
        "/auth/register",
        json={"name": "Insights User", "email": "insights_user@example.com", "password": "pytest-pass-12"},
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    empty = client.get("/insights", headers=h)
    assert empty.status_code == 200
    assert "summary" in empty.json()

    client.post("/journal", headers=h, json={"text": "I feel anxious and stressed today."})
    client.post("/journal", headers=h, json={"text": "I still feel worried, but a little hopeful."})
    client.post("/journal", headers=h, json={"text": "I managed to calm down with breathing."})

    res = client.get("/insights", headers=h)
    assert res.status_code == 200
    body = res.json()
    assert "summary" in body
    assert "avg_polarity" in body
    assert "dominant_emotion" in body
    assert body["trend"] in ("positive", "negative", "stable")
    assert isinstance(body["insights"], list)
    assert isinstance(body["suggestions"], list)
