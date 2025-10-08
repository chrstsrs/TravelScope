from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Float, Integer
from app.db.base import Base


class Hotel(Base):
    __tablename__ = "hotels"
    hotelID: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    price: Mapped[int | None] = mapped_column(Integer, nullable=True)
