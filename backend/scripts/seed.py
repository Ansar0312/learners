"""Load demo data:  python -m scripts.seed   (add --reset to wipe tables first).

  --add-missing   keep existing data and only add demo sessions/reviews that are missing
                  (used to update the deployed database without deleting real accounts)

Demo accounts (password for all: demo1234): aigerim, dias, madina, alikhan
Includes past sessions with reviews, online sessions and one past session that
madina can still review (to show the review feature in the defence).
"""
import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text

from app.database import SessionLocal
from app.models import Booking, Message, Notification, Review, TutoringSession, User
from app.security import hash_password
from app.services.session_service import new_meeting_url

DEMO_PASSWORD = "demo1234"
USERS = ["aigerim", "dias", "madina", "alikhan"]
# extra feature: public profile (full name, major, year of study, bio); filled only if empty
PROFILES = {
    "aigerim": ("Aigerim Sadykova", "Mathematics", 4, "Calculus and statistics tutor. I explain with lots of small examples."),
    "dias": ("Dias Nurlanov", "Computer Science", 3, "Python, algorithms and physics. Ask me anything about recursion!"),
    "madina": ("Madina Omarova", "Chemistry", 2, "Chemistry student. Learning Python and calculus this semester."),
    "alikhan": ("Alikhan Serikov", "Information Systems", 3, "SQL and academic English. IELTS 7.5."),
}
# title, subject, tutor, days from now (negative = past), hour (Almaty), place, online, booked by
SESSIONS = [
    ("Limits and derivatives, from scratch", "Calculus", "aigerim", 1, 16, "Library, room 2", False, None),
    ("Python loops and functions", "Programming", "dias", 2, 14, "Lab B-204", False, "madina"),
    ("Hypothesis testing without tears", "Statistics", "aigerim", 3, 11, "Online", True, None),
    ("Kinematics problem set", "Physics", "dias", 4, 17, "Library, room 4", False, None),
    ("Essay structure and thesis statements", "English", "alikhan", 5, 15, "Online", True, "dias"),
    ("Organic chemistry basics", "Chemistry", "madina", 6, 13, "Lab C-110", False, None),
    ("SQL joins with real examples", "Programming", "alikhan", 7, 18, "Lab B-204", False, None),
    ("Integrals: substitution method", "Calculus", "aigerim", 9, 15, "Library, room 2", False, None),
    # past sessions (history, reviews, certificate)
    ("Derivatives practice before midterm", "Calculus", "aigerim", -14, 16, "Library, room 2", False, "dias"),
    ("Recursion explained", "Programming", "dias", -10, 14, "Lab B-204", False, "alikhan"),
    ("Confidence intervals", "Statistics", "aigerim", -7, 11, "Online", True, "alikhan"),
    ("Newton's laws workshop", "Physics", "dias", -5, 17, "Library, room 4", False, "madina"),
    ("Chain rule drills", "Calculus", "aigerim", -2, 15, "Study hall", False, "madina"),  # not reviewed yet
]
# (session title, rating, comment)
REVIEWS = [
    ("Derivatives practice before midterm", 5, "Aigerim explains step by step, I finally got it."),
    ("Recursion explained", 4, "Good examples, a bit fast at the end."),
    ("Confidence intervals", 5, "Clear and patient. Recommend!"),
    ("Newton's laws workshop", 5, "Great problem set and tips for the exam."),
]

# Demo chats: (session title, student, [(sender, text), ...])
CHATS = [
    ("Python loops and functions", "madina", [
        ("madina", "Hi Dias! Should I bring my laptop?"),
        ("dias", "Yes, please — we will write code together. Install Python 3.12 before."),
        ("madina", "Great, see you on Friday!"),
    ]),
    ("Essay structure and thesis statements", "dias", [
        ("dias", "Hello! Can we focus on the introduction paragraph? I have a draft."),
    ]),
]
# (session title, tutor reply)
REPLIES = [("Derivatives practice before midterm", "Thank you, Dias! Good luck on the midterm 🍀")]


def add_social(db) -> int:
    """Chats, a review reply and notifications for demo data. Safe to run again: skips what exists."""
    users = {u.username: u for u in db.scalars(select(User).where(User.username.in_(USERS)))}
    added = 0
    for title, student, msgs in CHATS:
        b = db.scalar(
            select(Booking).join(Booking.session)
            .where(TutoringSession.title == title, Booking.student_id == users[student].id, Booking.status == "active")
        )
        if b is None or db.scalar(select(Message.id).where(Message.booking_id == b.id).limit(1)):
            continue
        tutor_id = b.session.tutor_id
        db.add(Notification(user_id=tutor_id, kind="booking_created", session_id=b.session_id, booking_id=b.id,
                            text=f"{student} booked your session “{title}”", is_read=True))
        for sender, text_ in msgs:
            db.add(Message(booking_id=b.id, sender_id=users[sender].id, body=text_))
            added += 1
        last_sender = users[msgs[-1][0]].id
        recipient = tutor_id if last_sender == b.student_id else b.student_id
        db.add(Notification(user_id=recipient, kind="message_received", session_id=b.session_id, booking_id=b.id,
                            text=f"New message from {msgs[-1][0]} about “{title}”"))
    for title, reply in REPLIES:
        r = db.scalar(select(Review).join(Review.booking).join(Booking.session).where(TutoringSession.title == title))
        if r is not None and not r.tutor_reply:
            r.tutor_reply, r.replied_at = reply, datetime.now(timezone.utc) - timedelta(days=10)
            db.add(Notification(user_id=r.author_id, kind="review_reply", booking_id=r.booking_id,
                                text=f"The tutor replied to your review of “{title}”", is_read=True))
            db.add(Notification(user_id=r.tutor_id, kind="review_received", booking_id=r.booking_id,
                                text=f"You got a {r.rating}★ review for “{title}”", is_read=True))
    return added


def main() -> None:
    db = SessionLocal()
    try:
        if "--reset" in sys.argv:
            db.execute(text("TRUNCATE favorites, waitlist, notifications, messages, reviews, bookings, tutoring_sessions, users RESTART IDENTITY CASCADE"))
            db.commit()
        add_missing = "--add-missing" in sys.argv
        if db.scalar(select(User.id).limit(1)) and not add_missing:
            print("Database already has users; run with --reset to reload, or --add-missing to add new demo data.")
            return
        users = {u.username: u for u in db.scalars(select(User).where(User.username.in_(USERS)))}
        for name in USERS:
            if name not in users:
                users[name] = User(username=name, password_hash=hash_password(DEMO_PASSWORD))
                db.add(users[name])
            u = users[name]
            full_name, major, year, bio = PROFILES[name]
            if not any((u.full_name, u.major, u.study_year, u.bio)):  # never overwrite user edits
                u.full_name, u.major, u.study_year, u.bio = full_name, major, year, bio
        db.flush()
        existing = {(s.tutor_id, s.title): s for s in db.scalars(select(TutoringSession))}
        added = 0
        today = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        bookings: dict[str, Booking] = {}
        sessions: dict[str, TutoringSession] = {}
        for title, subject, tutor, days, hour, place, online, student in SESSIONS:
            old = existing.get((users[tutor].id, title))
            if old is not None:
                if online and not old.is_online:  # turn the demo session into an online one
                    old.is_online, old.place, old.meeting_url = True, "Online", new_meeting_url()
                continue
            added += 1
            s = TutoringSession(
                title=title, subject=subject, tutor_id=users[tutor].id, place=place,
                starts_at=(today + timedelta(days=days)).replace(hour=hour - 5),  # UTC+5 (Almaty)
                is_online=online, meeting_url=new_meeting_url() if online else None,
            )
            db.add(s)
            db.flush()
            sessions[title] = s
            if student:
                b = Booking(session_id=s.id, student_id=users[student].id, status="active")
                db.add(b)
                db.flush()
                bookings[title] = b
        for title, rating, comment in REVIEWS:
            b = bookings.get(title)
            if b is None:  # session existed before, leave it as it is
                continue
            db.add(Review(booking_id=b.id, author_id=b.student_id, tutor_id=sessions[title].tutor_id,
                          rating=rating, comment=comment,
                          created_at=sessions[title].starts_at + timedelta(hours=3)))
        db.flush()
        messages = add_social(db)
        db.commit()
        print(f"Added {added} sessions, {messages} chat messages (demo users: {', '.join(USERS)}). "
              f"Password for all: {DEMO_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
