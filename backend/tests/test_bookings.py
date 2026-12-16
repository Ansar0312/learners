from tests.conftest import make_session


def test_book_session_success(client, tutor, student):
    s = make_session(client, tutor)
    r = client.post(f"/api/sessions/{s['id']}/book", headers=student)
    assert r.status_code == 201
    assert r.json()["status"] == "active"
    seen = client.get(f"/api/sessions/{s['id']}", headers=student).json()
    assert seen["is_booked"] is True and seen["my_booking_id"] == r.json()["id"]


def test_self_booking_rejected(client, tutor):
    s = make_session(client, tutor)
    r = client.post(f"/api/sessions/{s['id']}/book", headers=tutor)
    assert r.status_code == 400
    assert "own session" in r.json()["detail"]


def test_second_booking_rejected_when_full(client, tutor, student, other):
    s = make_session(client, tutor)
    assert client.post(f"/api/sessions/{s['id']}/book", headers=student).status_code == 201
    r = client.post(f"/api/sessions/{s['id']}/book", headers=other)
    assert r.status_code == 409
    assert client.post(f"/api/sessions/{s['id']}/book", headers=student).status_code == 409


def test_cancel_makes_session_available_and_rebooking_works(client, tutor, student, other):
    s = make_session(client, tutor)
    booking = client.post(f"/api/sessions/{s['id']}/book", headers=student).json()
    r = client.post(f"/api/bookings/{booking['id']}/cancel", headers=student)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert client.get(f"/api/sessions/{s['id']}", headers=other).json()["is_booked"] is False
    assert client.post(f"/api/sessions/{s['id']}/book", headers=other).status_code == 201


def test_tutor_can_cancel_and_sees_student_in_overview(client, tutor, student):
    s = make_session(client, tutor)
    booking = client.post(f"/api/sessions/{s['id']}/book", headers=student).json()
    overview = client.get("/api/sessions/mine", headers=tutor).json()
    assert overview[0]["student"]["username"] == "student_dias"
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=tutor).status_code == 200
    assert client.get("/api/sessions/mine", headers=tutor).json()[0]["student"] is None


def test_unrelated_user_cannot_cancel(client, tutor, student, other):
    s = make_session(client, tutor)
    booking = client.post(f"/api/sessions/{s['id']}/book", headers=student).json()
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=other).status_code == 403
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=student).status_code == 200
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=student).status_code == 409


def test_my_bookings_lists_only_mine(client, tutor, student, other):
    s1 = make_session(client, tutor)
    s2 = make_session(client, tutor, title="Second")
    client.post(f"/api/sessions/{s1['id']}/book", headers=student)
    client.post(f"/api/sessions/{s2['id']}/book", headers=other)
    mine = client.get("/api/bookings/me", headers=student).json()
    assert [b["session"]["id"] for b in mine] == [s1["id"]]

