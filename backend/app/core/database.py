from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings

_url = settings.database_url

if _url.startswith("sqlite"):
    # SQLite sirf pytest ke liye use hota hai
    engine = create_engine(_url, connect_args={"check_same_thread": False}, poolclass=StaticPool)
else:
    engine = create_engine(_url, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Har request ko ek database session milta hai."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
