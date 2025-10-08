from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Float, Integer
from app.db.base import Base


class Event(Base):
    __tablename__ = "events"
    eventID: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
