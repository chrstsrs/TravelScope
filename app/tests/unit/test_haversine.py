import math
from app.services.geo import haversine_km


def test_haversine_same_point():
    d = haversine_km(51.5, -0.12, 51.5, -0.12)
    assert d == 0.0


def test_haversine_known_distance_london_paris():
    d = haversine_km(51.5074, -0.1278, 48.8566, 2.3522)
    assert math.isclose(d, 343, rel_tol=0.01, abs_tol=3.0)
