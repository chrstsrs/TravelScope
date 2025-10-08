from app.db.models.event import Event
from app.db.models.hotel import Hotel


def seed_event_and_hotels_with_prices(db):
    ev = Event(latitude=51.509865, longitude=-0.118092)
    db.add(ev)
    db.flush()

    hotels = [
        Hotel(latitude=51.5074, longitude=-0.1278, price=150),
        Hotel(latitude=51.5155, longitude=-0.1420, price=220),
        Hotel(latitude=51.5033, longitude=-0.1196, price=180),
        Hotel(
            latitude=51.4000, longitude=-0.2000, price=None
        ),  # farther, outside small radius
    ]
    db.add_all(hotels)
    db.commit()
    return ev


def test_filtering_by_radius_and_sort_by_travel_time(client, db):
    ev = seed_event_and_hotels_with_prices(db)

    r = client.get(f"/search?event_id={ev.eventID}&radius_km=3&sort_by=travel_time")
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data) >= 3  # three near hotels

    times = [min(item["estimated_travel"].values()) for item in data]
    assert times == sorted(times)


def test_sort_by_distance(client, db):
    ev = seed_event_and_hotels_with_prices(db)

    r = client.get(f"/search?event_id={ev.eventID}&"
                   f"radius_km=10&sort_by=distance"
    )
    assert r.status_code == 200
    distances = [it["distance_km"] for it in r.json()["data"]]
    assert distances == sorted(distances)


def test_sort_by_price_with_mock_prices(client, db):
    ev = seed_event_and_hotels_with_prices(db)

    r = client.get(f"/search?event_id={ev.eventID}&radius_km=10&sort_by=price")
    assert r.status_code == 200
    data = r.json()["data"]

    # Verify ordered by price ascending with NULLs last
    id_price = {h.hotelID: h.price for h in db.query(Hotel).all()}
    ordered_prices = [id_price[item["hotelID"]] for item in data]
    priced = [p for p in ordered_prices if p is not None]
    none_tail = [p for p in ordered_prices if p is None]
    assert priced == sorted(priced)
    assert all(p is None for p in none_tail)
