"""Extra features: notifications, booking chat, tutor reply to a review."""
from tests.conftest import make_session
from tests.test_extras import past_booked_session


def book(client, tutor, student):
    s = make_session(client, tutor)
    b = client.post(f"/api/sessions/{s['id']}/book", headers=student).json()
    return s, b


def test_booking_and_cancel_create_notifications(client, tutor, student):
    s, b = book(client, tutor, student)
    n = client.get("/api/notifications", headers=tutor).json()
    assert n["unread"] == 1 and n["items"][0]["kind"] == "booking_created"
    assert "student_dias" in n["items"][0]["text"]
    client.post(f"/api/bookings/{b['id']}/cancel", headers=tutor)
    n = client.get("/api/notifications", headers=student).json()
    assert n["items"][0]["kind"] == "booking_cancelled"


def test_session_change_notifies_booked_student(client, tutor, student):
    s, _ = book(client, tutor, student)
    client.patch(f"/api/sessions/{s['id']}", json={"place": "Room 5"}, headers=tutor)
    kinds = [x["kind"] for x in client.get("/api/notifications", headers=student).json()["items"]]
    assert kinds == ["session_changed"]
    client.delete(f"/api/sessions/{s['id']}", headers=tutor)
    kinds = [x["kind"] for x in client.get("/api/notifications", headers=student).json()["items"]]
    assert kinds[0] == "session_deleted"


def test_cannot_read_someone_elses_notification(client, tutor, student, other):
    book(client, tutor, student)
    nid = client.get("/api/notifications", headers=tutor).json()["items"][0]["id"]
    assert client.post(f"/api/notifications/{nid}/read", headers=other).status_code == 404
    assert client.post(f"/api/notifications/{nid}/read", headers=tutor).json()["is_read"] is True
    assert client.get("/api/notifications/unread-count", headers=tutor).json()["unread"] == 0


def test_chat_between_participants(client, tutor, student):
    s, b = book(client, tutor, student)
    r = client.post(f"/api/bookings/{b['id']}/messages", json={"body": "Hi! Should I bring my notes?"}, headers=student)
    assert r.status_code == 201 and r.json()["is_mine"] is True
    client.post(f"/api/bookings/{b['id']}/messages", json={"body": "Second message"}, headers=student)
    counts = client.get("/api/notifications/unread-count", headers=tutor).json()
    assert counts["messages"] == 1  # one notification per chat, not per message
    convs = client.get("/api/chats", headers=tutor).json()
    assert convs[0]["has_unread"] is True and convs[0]["other"]["username"] == "student_dias"
    chat = client.get(f"/api/bookings/{b['id']}/messages", headers=tutor).json()
    assert [m["body"] for m in chat["messages"]] == ["Hi! Should I bring my notes?", "Second message"]
    assert chat["can_send"] is True
    assert client.get("/api/notifications/unread-count", headers=tutor).json()["messages"] == 0  # opened = read
    newer = client.get(f"/api/bookings/{b['id']}/messages", params={"after_id": chat["messages"][0]["id"]}, headers=tutor).json()
    assert [m["body"] for m in newer["messages"]] == ["Second message"]


def test_outsider_cannot_read_or_write_chat(client, tutor, student, other):
    _, b = book(client, tutor, student)
    assert client.get(f"/api/bookings/{b['id']}/messages", headers=other).status_code == 403
    assert client.post(f"/api/bookings/{b['id']}/messages", json={"body": "hey"}, headers=other).status_code == 403


def test_chat_rules_blank_and_cancelled(client, tutor, student):
    _, b = book(client, tutor, student)
    assert client.post(f"/api/bookings/{b['id']}/messages", json={"body": "   "}, headers=student).status_code == 422
    client.post(f"/api/bookings/{b['id']}/messages", json={"body": "ok"}, headers=student)
    client.post(f"/api/bookings/{b['id']}/cancel", headers=student)
    assert client.post(f"/api/bookings/{b['id']}/messages", json={"body": "late"}, headers=student).status_code == 400
    chat = client.get(f"/api/bookings/{b['id']}/messages", headers=student).json()
    assert chat["can_send"] is False and len(chat["messages"]) == 1  # history stays readable


def test_review_notification_and_tutor_reply(client, db, tutor, student, other):
    booking_id = past_booked_session(db, 1, 2)
    review = client.post(f"/api/bookings/{booking_id}/review", json={"rating": 5, "comment": "Great"}, headers=student).json()
    assert client.get("/api/notifications", headers=tutor).json()["items"][0]["kind"] == "review_received"
    assert client.post(f"/api/reviews/{review['id']}/reply", json={"reply": "x"}, headers=other).status_code == 403
    r = client.post(f"/api/reviews/{review['id']}/reply", json={"reply": "Thank you, good luck!"}, headers=tutor)
    assert r.status_code == 200 and r.json()["tutor_reply"] == "Thank you, good luck!"
    assert client.post(f"/api/reviews/{review['id']}/reply", json={"reply": "again"}, headers=tutor).status_code == 409
    assert client.get("/api/notifications", headers=student).json()["items"][0]["kind"] == "review_reply"
    profile = client.get("/api/users/1/profile", headers=other).json()
    assert profile["reviews"][0]["tutor_reply"] == "Thank you, good luck!"
    assert profile["rating_breakdown"]["5"] == 1
