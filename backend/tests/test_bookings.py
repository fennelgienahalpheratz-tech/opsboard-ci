import pytest

ROOM = "Meeting Room A"


def book(client, headers, start="2026-12-01T10:00:00+00:00", end="2026-12-01T11:00:00+00:00",
         resource=ROOM, notes=None):
    body = {"resource_name": resource, "start_time": start, "end_time": end}
    if notes is not None:
        body["notes"] = notes
    return client.post("/bookings/", json=body, headers=headers)


def test_create_booking(client, headers):
    r = book(client, headers, notes="Sprint planning")
    assert r.status_code == 201
    body = r.json()
    assert body["resource_name"] == ROOM
    assert body["notes"] == "Sprint planning"
    assert body["booked_by"] == 1


def test_booking_notes_are_optional(client, headers):
    r = book(client, headers)
    assert r.status_code == 201
    assert r.json()["notes"] is None


def test_end_before_start_is_rejected(client, headers):
    r = book(client, headers, start="2026-12-01T11:00:00+00:00", end="2026-12-01T10:00:00+00:00")
    assert r.status_code == 400


def test_zero_length_booking_is_rejected(client, headers):
    r = book(client, headers, start="2026-12-01T10:00:00+00:00", end="2026-12-01T10:00:00+00:00")
    assert r.status_code == 400


@pytest.mark.parametrize(
    "start,end",
    [
        ("2026-12-01T10:00:00+00:00", "2026-12-01T11:00:00+00:00"),  # exact same slot
        ("2026-12-01T09:30:00+00:00", "2026-12-01T10:30:00+00:00"),  # overlaps the start
        ("2026-12-01T10:30:00+00:00", "2026-12-01T11:30:00+00:00"),  # overlaps the end
        ("2026-12-01T10:15:00+00:00", "2026-12-01T10:45:00+00:00"),  # inside
        ("2026-12-01T09:00:00+00:00", "2026-12-01T12:00:00+00:00"),  # wraps around
    ],
)
def test_overlapping_booking_is_rejected(client, headers, start, end):
    assert book(client, headers).status_code == 201
    r = book(client, headers, start=start, end=end)
    assert r.status_code == 409


@pytest.mark.parametrize(
    "start,end",
    [
        ("2026-12-01T09:00:00+00:00", "2026-12-01T10:00:00+00:00"),  # ends exactly when it starts
        ("2026-12-01T11:00:00+00:00", "2026-12-01T12:00:00+00:00"),  # starts exactly when it ends
        ("2026-12-02T10:00:00+00:00", "2026-12-02T11:00:00+00:00"),  # next day
    ],
)
def test_back_to_back_booking_is_allowed(client, headers, start, end):
    assert book(client, headers).status_code == 201
    assert book(client, headers, start=start, end=end).status_code == 201


def test_same_slot_on_another_resource_is_allowed(client, headers):
    assert book(client, headers).status_code == 201
    assert book(client, headers, resource="Meeting Room B").status_code == 201


def test_overlap_is_checked_across_users(client, headers, other_headers):
    assert book(client, headers).status_code == 201
    assert book(client, other_headers).status_code == 409


def test_list_bookings_is_empty_at_first(client, headers):
    r = client.get("/bookings/", headers=headers)
    assert r.status_code == 200
    assert r.json() == []


def test_list_bookings_is_sorted_by_start_time(client, headers):
    book(client, headers, start="2026-12-03T10:00:00+00:00", end="2026-12-03T11:00:00+00:00")
    book(client, headers, start="2026-12-01T10:00:00+00:00", end="2026-12-01T11:00:00+00:00")
    book(client, headers, start="2026-12-02T10:00:00+00:00", end="2026-12-02T11:00:00+00:00")
    days = [b["start_time"][:10] for b in client.get("/bookings/", headers=headers).json()]
    assert days == ["2026-12-01", "2026-12-02", "2026-12-03"]


def test_cancel_own_booking(client, headers):
    booking_id = book(client, headers).json()["id"]
    assert client.delete(f"/bookings/{booking_id}", headers=headers).status_code == 204
    assert client.get("/bookings/", headers=headers).json() == []


def test_cancelled_slot_can_be_booked_again(client, headers):
    booking_id = book(client, headers).json()["id"]
    client.delete(f"/bookings/{booking_id}", headers=headers)
    assert book(client, headers).status_code == 201


def test_cancel_unknown_booking(client, headers):
    assert client.delete("/bookings/999", headers=headers).status_code == 404


def test_cannot_cancel_someone_elses_booking(client, headers, other_headers):
    booking_id = book(client, headers).json()["id"]
    assert client.delete(f"/bookings/{booking_id}", headers=other_headers).status_code == 403


def test_missing_fields_are_rejected(client, headers):
    r = client.post("/bookings/", json={"resource_name": ROOM}, headers=headers)
    assert r.status_code == 422


def test_invalid_datetime_is_rejected(client, headers):
    r = book(client, headers, start="next tuesday")
    assert r.status_code == 422
