from app.db.models.event import Event
from app.db.models.hotel import Hotel

MISSING_INVALID = "Missing/invalid params."


def seed_event_and_hotels(db):
    ev = Event(latitude=51.509865, longitude=-0.118092)
    db.add(ev)
    db.flush()
    db.add_all(
        [
            Hotel(latitude=51.5074, longitude=-0.1278, price=150),
            Hotel(latitude=51.5155, longitude=-0.1420, price=220),
            Hotel(latitude=51.5033, longitude=-0.1196, price=180),
        ]
    )
    db.commit()
    return ev


def test_modes_comma_separated_equals_repeated(client, db):
    ev = seed_event_and_hotels(db)

    r1 = client.get(
        f"/search?event_id={ev.eventID}&radius_km=3&modes=walking,driving&sort_by=travel_time"
    )
    r2 = client.get(
        f"/search?event_id={ev.eventID}&radius_km=3&modes=walking&modes=driving&sort_by=travel_time"
    )
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["data"] == r2.json()["data"]


def test_modes_comma_separated_trims_spaces(client, db):
    ev = seed_event_and_hotels(db)
    r = client.get(
        f"/search?event_id={ev.eventID}&r"
        f"adius_km=3&modes= walking , driving &sort_by=distance"
    )
    assert r.status_code == 200


def test_modes_comma_separated_invalid_value_returns_exact_400(client, db):
    ev = seed_event_and_hotels(db)
    r = client.get(
        f"/search?event_id={ev.eventID}&radius_km=3&modes=walking,hoverboard"
    )
    assert r.status_code == 400
    assert r.json() == {"detail": MISSING_INVALID}
