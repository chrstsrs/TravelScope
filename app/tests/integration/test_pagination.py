from app.db.models.event import Event
from app.db.models.hotel import Hotel


def seed_rows(db, n=10):
    ev = Event(latitude=51.509865, longitude=-0.118092)
    db.add(ev)
    db.flush()
    base_lat, base_lon = 51.509, -0.118
    for i in range(n):
        db.add(
            Hotel(
                latitude=base_lat + i * 0.001,
                longitude=base_lon - i * 0.001,
                price=100 + i,
            )
        )
    db.commit()
    return ev


def test_limit_offset_basic(client, db):
    ev = seed_rows(db, n=10)

    r1 = client.get(
        f"/search?event_id={ev.eventID}&radius_km=5&"
        f"sort_by=distance&limit=3&offset=0"
    )
    r2 = client.get(
        f"/search?event_id={ev.eventID}&radius_km=5&"
        f"sort_by=distance&limit=3&offset=3"
    )
    assert r1.status_code == r2.status_code == 200
    d1, d2 = r1.json()["data"], r2.json()["data"]

    assert len(d1) == 3
    assert len(d2) == 3
    assert set(x["hotelID"] for x in d1).isdisjoint(
        set(x["hotelID"] for x in d2)
    )


def test_offset_beyond_length_returns_empty_page(client, db):
    ev = seed_rows(db, n=5)
    r = client.get(
        f"/search?event_id={ev.eventID}&radius_km=5&"
        f"sort_by=travel_time&limit=10&offset=50"
    )
    assert r.status_code == 200
    assert r.json()["data"] == []
