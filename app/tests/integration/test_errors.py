from app.db.models.event import Event
from app.db.models.hotel import Hotel

MISSING_INVALID = "Missing/invalid params."
NOT_FOUND = "Event not found, or no Hotels within vicinity."


def test_400_missing_param_event_id(client):
    r = client.get("/search?radius_km=3")
    assert r.status_code == 400
    assert r.json() == {"detail": MISSING_INVALID}


def test_400_invalid_mode(client, db):
    ev = Event(latitude=51.5, longitude=-0.12)
    db.add(ev)
    db.commit()
    r = client.get(f"/search?event_id={ev.eventID}&radius_km=3&modes=jetpack")
    assert r.status_code == 400
    assert r.json() == {"detail": MISSING_INVALID}


def test_404_event_not_found(client):
    r = client.get("/search?event_id=999999&radius_km=3")
    assert r.status_code == 404
    assert r.json() == {"detail": NOT_FOUND}


def test_404_no_hotels_within_vicinity(client, db):
    ev = Event(latitude=51.5, longitude=-0.12)
    db.add(ev)
    # a far hotel so none within tiny radius
    db.add(Hotel(latitude=52.5, longitude=0.0, price=100))
    db.commit()
    r = client.get(f"/search?event_id={ev.eventID}&radius_km=0.1")
    assert r.status_code == 404
    assert r.json() == {"detail": NOT_FOUND}
