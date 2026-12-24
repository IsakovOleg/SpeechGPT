from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    model: Mapped[str] = mapped_column(String(80))
    duration_ms: Mapped[float] = mapped_column(Float)
    processing_ms: Mapped[float] = mapped_column(Float)
    threshold: Mapped[float] = mapped_column(Float)
    segment_count: Mapped[int] = mapped_column(Integer)


def make_engine(url: str):
    args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=args, pool_pre_ping=True)


def make_sessions(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)
