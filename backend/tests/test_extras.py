"""Extra (not required) features: reviews, online sessions, recommendations, profile, search."""
from datetime import datetime, timedelta, timezone

from app.models import Booking, TutoringSession
from tests.conftest import make_session


def past_booked_session(db, tutor_id: int, student_id: int, subject: str = "Calculus") -> int:
    """Sessions in the past can't be created through the API, so insert one directly. Returns booking id."""
    s = TutoringSession(
        tutor_id=tutor_id, title="Past session", subject=subject, place="Library",
        starts_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db.add(s)
    db.flush()
    b = Booking(session_id=s.id, student_id=student_id, status="active")
    db.add(b)
    db.commit()
    return b.id


# ids from conftest fixtures: tutor=1, student=2, other=3

def test_review_after_session_updates_tutor_rating(client, db, tutor, student):
    booking_id = past_booked_session(db, 1, 2)
    r = client.post(f"/api/bookings/{booking_id}/review", json={"rating": 5, "comment": "Very clear!"}, headers=student)
    assert r.status_code == 201
    future = make_session(client, tutor)
    assert future["tutor_rating"] == 5.0 and future["tutor_reviews"] == 1
    profile = client.get("/api/users/1/profile", headers=student).json()
    assert profile["average_rating"] == 5.0
    assert profile["reviews"][0]["comment"] == "Very clear!"
    assert profile["sessions_taught"] == 1 and profile["certificate_eligible"] is True


def test_review_before_session_rejected(client, tutor, student):
    s = make_session(client, tutor)
    booking = client.post(f"/api/sessions/{s['id']}/book", headers=student).json()
    r = client.post(f"/api/bookings/{booking['id']}/review", json={"rating": 4}, headers=student)
    assert r.status_code == 400


def test_review_by_other_user_rejected(client, db, tutor, student, other):
    booking_id = past_booked_session(db, 1, 2)
    assert client.post(f"/api/bookings/{booking_id}/review", json={"rating": 1}, headers=other).status_code == 403
    assert client.post(f"/api/bookings/{booking_id}/review", json={"rating": 5}, headers=tutor).status_code == 403


def test_duplicate_and_invalid_review_rejected(client, db, tutor, student):
    booking_id = past_booked_session(db, 1, 2)
    assert client.post(f"/api/bookings/{booking_id}/review", json={"rating": 6}, headers=student).status_code == 422
    assert client.post(f"/api/bookings/{booking_id}/review", json={"rating": 4}, headers=student).status_code == 201
    assert client.post(f"/api/bookings/{booking_id}/review", json={"rating": 5}, headers=student).status_code == 409


def test_meeting_link_only_for_participants(client, tutor, student, other):
    s = make_session(client, tutor, is_online=True, place="Online")
    assert s["meeting_url"].startswith("https://meet.jit.si/learners-")
    assert client.get(f"/api/sessions/{s['id']}", headers=other).json()["meeting_url"] is None
    client.post(f"/api/sessions/{s['id']}/book", headers=student)
    assert client.get(f"/api/sessions/{s['id']}", headers=student).json()["meeting_url"] == s["meeting_url"]
    assert client.get(f"/api/sessions/{s['id']}", headers=other).json()["meeting_url"] is None


def test_switching_offline_removes_link(client, tutor):
    s = make_session(client, tutor, is_online=True, place="Online")
    r = client.patch(f"/api/sessions/{s['id']}", json={"is_online": False, "place": "Lab"}, headers=tutor)
    assert r.json()["is_online"] is False and r.json()["meeting_url"] is None


def test_past_session_with_student_cannot_be_edited_or_deleted(client, db, tutor, student):
    past_booked_session(db, 1, 2)
    session_id = db.query(TutoringSession.id).scalar()
    assert client.patch(f"/api/sessions/{session_id}", json={"title": "x"}, headers=tutor).status_code == 400
    assert client.delete(f"/api/sessions/{session_id}", headers=tutor).status_code == 400


def test_recommendations_prefer_known_subject_and_skip_own(client, db, tutor, student, other):
    past_booked_session(db, 3, 2, subject="Physics")  # student studied Physics before
    make_session(client, tutor, subject="Calculus", title="Calc")
    make_session(client, tutor, subject="Physics", title="Waves")
    make_session(client, student, subject="Physics", title="My own")
    recs = client.get("/api/sessions/recommended", headers=student).json()
    assert recs[0]["title"] == "Waves" and "Physics" in recs[0]["reason"]
    assert all(not r["is_mine"] for r in recs)


def test_search_and_past_sessions_hidden(client, db, tutor, student):
    past_booked_session(db, 1, 2)
    make_session(client, tutor, title="Integrals for beginners")
    make_session(client, tutor, title="Vectors")
    titles = [s["title"] for s in client.get("/api/sessions", params={"q": "integr"}, headers=student).json()]
    assert titles == ["Integrals for beginners"]
    all_titles = [s["title"] for s in client.get("/api/sessions", headers=student).json()]
    assert "Past session" not in all_titles
