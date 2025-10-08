from typing import Dict
from sqlalchemy.orm import Session


def estimate_seconds_by_mode(session: Session, distance_km: float) -> (
        Dict)[str, int]:
    """
    Compute travel-time estimates (seconds) by mode using fixed constants.
    - Walking: 5 km/h
    - Driving: 30 km/h
    - Public transport: 25 km/h + 8 minutes fixed overhead
    Results are rounded to the nearest whole number (int).
    """
    speeds = {
        "walking": 5.0,
        "driving": 30.0,
        "public_transport": 25.0,
    }

    result: Dict[str, int] = {}
    for mode, v_kmh in speeds.items():
        seconds = (distance_km / v_kmh) * 3600.0
        if mode == "public_transport":
            seconds += 480
        result[mode] = int(round(seconds))
    return result
