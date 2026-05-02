"""Broad API and static route checks — one exercise per major feature area."""

from __future__ import annotations

import uuid


def _unique_email(prefix: str = "cov") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}@example.com"


def _register(client, name: str = "Coverage User", password: str = "pytest-pass-12") -> tuple[str, str, dict]:
    email = _unique_email()
    r = client.post("/auth/register", json={"name": name, "email": email, "password": password})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    return token, email, me.json()


def test_root_health_static_pages(client):
    root = client.get("/")
    assert root.status_code == 200
    body = root.json()
    assert body.get("service") == "Calm Companion"
    assert "/docs" in str(body.get("docs", ""))

    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    app_page = client.get("/app")
    assert app_page.status_code == 200
    assert "Calm Companion" in app_page.text or "calm" in app_page.text.lower()

    player = client.get("/music/player")
    assert player.status_code == 200
    assert "music" in player.text.lower() or "youtube" in player.text.lower()


def test_auth_login_me_after_register(client):
    password = "unique-login-pass-9"
    token, email, me = _register(client, password=password)
    assert me["email"] == email.lower()

    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token2 = login.json()["access_token"]
    me2 = client.get("/auth/me", headers={"Authorization": f"Bearer {token2}"})
    assert me2.status_code == 200
    assert me2.json()["id"] == me["id"]


def test_journal_list_stats_delete_entry(client):
    token, _, me = _register(client)
    h = {"Authorization": f"Bearer {token}"}
    uid = me["id"]

    create = client.post("/journal", headers=h, json={"text": "First entry for list and delete."})
    assert create.status_code == 200
    entry_id = create.json()["entry"]["id"]

    lst = client.get(f"/journal/{uid}", headers=h)
    assert lst.status_code == 200
    rows = lst.json()
    assert any(r["id"] == entry_id for r in rows)

    s1 = client.get("/journal/stats", headers=h)
    assert s1.status_code == 200
    assert s1.json()["entry_count"] >= 1

    s2 = client.get(f"/journal/{uid}/stats", headers=h)
    assert s2.status_code == 200
    assert s2.json()["entry_count"] == s1.json()["entry_count"]

    dele = client.delete(f"/journal/{uid}/{entry_id}", headers=h)
    assert dele.status_code == 204

    s3 = client.get("/journal/stats", headers=h)
    assert s3.json()["entry_count"] == s1.json()["entry_count"] - 1


def test_chat_threads_messages_and_citation_mode(client):
    token, _, me = _register(client)
    h = {"Authorization": f"Bearer {token}"}
    uid = me["id"]

    client.post("/journal", headers=h, json={"text": "I feel overwhelmed at work this week."})

    r1 = client.post("/chat", headers=h, json={"text": "Hello, I need a short supportive reply."})
    assert r1.status_code == 200
    body1 = r1.json()
    assert body1.get("response")
    tid = body1["thread_id"]

    threads = client.get("/chat/threads", headers=h)
    assert threads.status_code == 200
    assert any(t["id"] == tid for t in threads.json())

    msgs = client.get(f"/chat/threads/{tid}/messages", headers=h)
    assert msgs.status_code == 200
    assert len(msgs.json()) >= 2

    r2 = client.post(
        "/chat",
        headers=h,
        json={
            "text": "Please reflect on what I wrote in my journal.",
            "thread_id": tid,
            "citation_mode": True,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["thread_id"] == tid


def test_memory_create_list_delete(client):
    token, _, _ = _register(client)
    h = {"Authorization": f"Bearer {token}"}

    empty = client.get("/memory", headers=h)
    assert empty.status_code == 200
    assert empty.json() == []

    add = client.post("/memory", headers=h, json={"content": "Remember to stretch shoulders once an hour."})
    assert add.status_code == 200
    mid = add.json()["id"]

    one = client.get("/memory", headers=h)
    assert len(one.json()) == 1

    rm = client.delete(f"/memory/{mid}", headers=h)
    assert rm.status_code == 204

    again = client.get("/memory", headers=h)
    assert again.json() == []


def test_music_genres_recommend_from_journal_get_and_post(client):
    token, _, me = _register(client)
    h = {"Authorization": f"Bearer {token}"}

    g = client.get("/music/genres")
    assert g.status_code == 200
    gj = g.json()
    assert "moods" in gj and "primaries" in gj and "outcomes" in gj

    base = client.post(
        "/music/recommend",
        json={"mood": "sad", "primary": "sadness", "desired_outcome": "calm"},
    )
    assert base.status_code == 200
    assert base.json().get("tracks")

    client.post("/journal", headers=h, json={"text": "Sad day, low energy."})

    get_q = client.get(
        "/music/recommend/from-journal",
        headers=h,
        params={"include_silence_slots": "true", "silence_slot_seconds": "60"},
    )
    assert get_q.status_code == 200
    tget = get_q.json()["tracks"]
    assert any(x.get("kind") == "silence" for x in tget)

    post_b = client.post(
        "/music/recommend/from-journal",
        headers=h,
        json={"desired_outcome": "calm", "include_silence_slots": False},
    )
    assert post_b.status_code == 200
    assert post_b.json().get("tracks")


def test_music_from_profile_requires_sources(client):
    token, _, _ = _register(client)
    h = {"Authorization": f"Bearer {token}"}

    miss = client.post("/music/recommend/from-profile", headers=h, json={})
    assert miss.status_code == 404

    client.post("/journal", headers=h, json={"text": "A bit calmer today."})
    ok = client.post("/music/recommend/from-profile", headers=h, json={})
    assert ok.status_code == 200
    assert ok.json().get("tracks")


def test_spiritual_lectio_unknown_theme_404(client):
    r = client.post("/spiritual/lectio", json={"theme": "not_a_real_theme_seed", "source": "bible"})
    assert r.status_code == 404


def test_register_and_login_trigger_email_tasks_when_smtp_configured(client, monkeypatch):
    """Background mail uses send_plain_email; patch it to avoid real SMTP."""
    calls = []

    def capture(**kwargs):
        calls.append(kwargs)

    import calm_companion.core.config as app_config
    import calm_companion.services.mailer as mailer_mod

    monkeypatch.setattr(app_config, "EMAIL_NOTIFICATIONS_ENABLED", True)
    monkeypatch.setattr(app_config, "SMTP_HOST", "smtp.test.invalid")
    monkeypatch.setattr(app_config, "SMTP_FROM", "noreply@test.invalid")
    monkeypatch.setattr(mailer_mod, "send_plain_email", capture)

    email = _unique_email("mail")
    reg = client.post(
        "/auth/register",
        json={"name": "Mail User", "email": email, "password": "pytest-pass-12"},
    )
    assert reg.status_code == 200
    assert len(calls) == 1
    assert calls[0]["to_addr"] == email
    assert "Welcome" in calls[0]["subject"]

    calls.clear()
    login = client.post("/auth/login", json={"email": email, "password": "pytest-pass-12"})
    assert login.status_code == 200
    assert len(calls) == 1
    assert calls[0]["to_addr"] == email
    assert "Sign-in" in calls[0]["subject"]


def test_auth_data_summary_counts_memory(client):
    token, _, me = _register(client)
    h = {"Authorization": f"Bearer {token}"}

    client.post("/journal", headers=h, json={"text": "Journal for summary count."})
    client.post("/memory", headers=h, json={"content": "Manual memory line."})

    ds = client.get("/auth/data-summary", headers=h)
    assert ds.status_code == 200
    d = ds.json()
    assert d["user_id"] == me["id"]
    assert d["journal_entries"] >= 1
    assert d["saved_memories"] >= 1
