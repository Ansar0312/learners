"""Database-level rules (constraints and indexes), checked without going through the API."""
import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Booking, TutoringSession, User
from tests.conftest import make_session


def test_database_allows_only_one_active_booking(client, db, tutor, student, other):
    """Database-level guarantee (partial unique index), independent of the API code."""
    s = make_session(client, tutor)
    db.add(Booking(session_id=s["id"], student_id=2, status="active"))
    db.commit()
    db.add(Booking(session_id=s["id"], student_id=3, status="active"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_database_rejects_unknown_subject(db):
    from datetime import datetime, timedelta, timezone

    user = User(username="dbuser", password_hash="x")
    db.add(user)
    db.flush()
    db.add(TutoringSession(tutor_id=user.id, title="T", subject="Astrology", place="P",
                           starts_at=datetime.now(timezone.utc) + timedelta(days=1)))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_username_unique_ignoring_case(db):
    db.add_all([User(username="Aigerim", password_hash="x"), User(username="aigerim", password_hash="y")])
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_one_review_per_booking_and_rating_range(client, db, tutor, student):
    from datetime import datetime, timedelta, timezone

    from app.models import Review

    s = TutoringSession(tutor_id=1, title="T", subject="Physics", place="P",
                        starts_at=datetime.now(timezone.utc) - timedelta(days=1))
    db.add(s)
    db.flush()
    b = Booking(session_id=s.id, student_id=2, status="active")
    db.add(b)
    db.commit()
    db.add(Review(booking_id=b.id, author_id=2, tutor_id=1, rating=9))
    with pytest.raises(IntegrityError):  # CHECK rating BETWEEN 1 AND 5
        db.commit()
    db.rollback()
    db.add(Review(booking_id=b.id, author_id=2, tutor_id=1, rating=5))
    db.commit()
    db.add(Review(booking_id=b.id, author_id=2, tutor_id=1, rating=4))
    with pytest.raises(IntegrityError):  # UNIQUE booking_id
        db.commit()
    db.rollback()


def test_online_session_must_have_link(db):
    from datetime import datetime, timedelta, timezone

    user = User(username="online", password_hash="x")
    db.add(user)
    db.flush()
    db.add(TutoringSession(tutor_id=user.id, title="T", subject="Physics", place="Online", is_online=True,
                           starts_at=datetime.now(timezone.utc) + timedelta(days=1)))
    with pytest.raises(IntegrityError):  # CHECK is_online = (meeting_url IS NOT NULL)
        db.commit()
    db.rollback()


def test_message_body_and_notification_kind_checked(client, db, tutor, student):
    from app.models import Message, Notification

    s = make_session(client, tutor)
    b = client.post(f"/api/sessions/{s['id']}/book", headers=student).json()
    db.add(Message(booking_id=b["id"], sender_id=2, body="   "))
    with pytest.raises(IntegrityError):  # CHECK body not blank
        db.commit()
    db.rollback()
    db.add(Notification(user_id=1, kind="spam", text="x"))
    with pytest.raises(IntegrityError):  # CHECK kind in the known list
        db.commit()
    db.rollback()


def test_study_year_must_be_1_to_6(db):
    db.add(User(username="year7", password_hash="x", study_year=7))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_waitlist_one_entry_per_student_and_session(client, db, tutor, student):
    from app.models import WaitlistEntry

    s = make_session(client, tutor)
    db.add_all([WaitlistEntry(session_id=s["id"], user_id=2), WaitlistEntry(session_id=s["id"], user_id=2)])
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
