import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.instrument import Instrument
from app.models.user import User, UserRole

DEFAULT_TEST_URL = settings.DATABASE_URL.rsplit("/", 1)[0] + "/music_academy_test"
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", DEFAULT_TEST_URL)


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True, future=True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    db = TestingSessionLocal()
    try:
        # Clean all tables between tests? We run a cohesive sequential workflow module,
        # or seed instruments & admin once if empty.
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module")
def client(test_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)

    # Seed initial instruments and single Main Admin for the test run
    db = TestingSessionLocal()
    try:
        if db.query(Instrument).count() == 0:
            for name in ["Keyboard", "Piano", "Guitar", "Violin", "Drums", "Flute", "Vocal", "Other"]:
                db.add(Instrument(name=name, description=f"{name} lessons", is_active=True))
        if not db.query(User).filter(User.role == UserRole.MAIN_ADMIN.value).first():
            db.add(
                User(
                    username="testadmin",
                    email="testadmin@academy.com",
                    password_hash=hash_password("AdminPass@123"),
                    role=UserRole.MAIN_ADMIN.value,
                    is_active=True,
                )
            )
        db.commit()
    finally:
        db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
