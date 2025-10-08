from sqlalchemy.orm import Session
from app.db.models.event import Event


def get_event(session: Session, event_id: int) -> Event | None:
    return session.get(Event, event_id)
