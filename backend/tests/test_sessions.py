from datetime import datetime, timedelta, timezone

from tests.conftest import future_iso, make_session


def test_create_session_success(client, tutor):
    s = make_session(client, tutor)
    assert s["title"] == "Limits and derivatives"
    assert s["is_mine"] is True and s["is_booked"] is False
    listed = client.get("/api/sessions", headers=tutor).json()
    assert [x["id"] for x in listed] == [s["id"]]


def test_update_and_delete_own_session(client, tutor):
    s = make_session(client, tutor)
    r = client.patch(f"/api/sessions/{s['id']}", json={"title": "Integrals"}, headers=tutor)
    assert r.status_code == 200 and r.json()["title"] == "Integrals"
    assert client.delete(f"/api/sessions/{s['id']}", headers=tutor).status_code == 204
    assert client.get(f"/api/sessions/{s['id']}", headers=tutor).status_code == 404


def test_other_user_cannot_modify_or_delete(client, tutor, other):
    s = make_session(client, tutor)
    r = client.patch(f"/api/sessions/{s['id']}", json={"title": "Hacked"}, headers=other)
    assert r.status_code == 403
    assert client.delete(f"/api/sessions/{s['id']}", headers=other).status_code == 403
    assert client.get(f"/api/sessions/{s['id']}", headers=tutor).json()["title"] == "Limits and derivatives"


def test_tutor_id_from_client_is_ignored(client, tutor, other):
    r = client.post(
        "/api/sessions",
        json={"title": "x", "subject": "Physics", "starts_at": future_iso(), "place": "Lab", "tutor_id": 999},
        headers=other,
    )
    assert r.status_code == 422  # unknown fields are rejected, the tutor is always the logged-in user


def test_invalid_session_input_rejected(client, tutor):
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    bad = [
        {"title": "", "subject": "Calculus", "starts_at": future_iso(), "place": "Lab"},
        {"title": "Ok", "subject": "Astrology", "starts_at": future_iso(), "place": "Lab"},
        {"title": "Ok", "subject": "Calculus", "starts_at": past, "place": "Lab"},
        {"title": "Ok", "subject": "Calculus", "starts_at": future_iso(), "place": "x" * 61},
    ]
    for body in bad:
        r = client.post("/api/sessions", json=body, headers=tutor)
        assert r.status_code == 422, body
        assert r.json()["detail"]


def test_subject_filter(client, tutor):
    make_session(client, tutor, subject="Calculus")
    make_session(client, tutor, subject="Physics", title="Kinematics")
    r = client.get("/api/sessions", params={"subject": "Physics"}, headers=tutor)
    assert [s["subject"] for s in r.json()] == ["Physics"]
