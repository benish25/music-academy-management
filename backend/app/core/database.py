from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.sqlalchemy_database_url,
    pool_pre_ping=True,
    future=True,
)


@event.listens_for(engine, "connect")
def set_session_timezone(dbapi_connection, connection_record):
    """Ensure every PostgreSQL session uses Asia/Kolkata timezone."""
    try:
        with dbapi_connection.cursor() as cursor:
            cursor.execute("SET TIME ZONE 'Asia/Kolkata'")
    except Exception:
        # Non-Postgres test engines (if any) ignore SET TIME ZONE
        pass


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
