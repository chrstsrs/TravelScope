from sqlalchemy.orm import Session
from typing import Iterable
from app.db.models.hotel import Hotel


def list_hotels(session: Session) -> Iterable[Hotel]:
    return session.query(Hotel).all()
