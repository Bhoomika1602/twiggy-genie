
import uuid

from sqlalchemy import Integer, JSON, String, Float
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=True,
    )

    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    diet: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    allergens: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    budget: Mapped[int] = mapped_column(
        Integer,
        default=500,
        server_default="500",
        nullable=False,
    )

    address: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    address_lat: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    address_lng: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
