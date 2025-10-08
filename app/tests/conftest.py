import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from app.db.base import Base
from app.db import session as app_session
from app.db.models.event import Event
from app.db.models.hotel import Hotel

TEST_DB_URL = "sqlite+pysqlite:///./travelscope_test.db"


@pytest.fixture(scope="session")
def engine():
    engine = create_engine(
        TEST_DB_URL, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def SessionTesting(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture(autouse=True)
def _patch_app_session(SessionTesting, monkeypatch):
    # Make the app use our SQLite testing session
    monkeypatch.setattr(app_session, "SessionLocal", SessionTesting)
    yield


@pytest.fixture
def db(SessionTesting):
    """Fresh DB session per test; wipe rows between tests."""
    session = SessionTesting()
    try:
        session.query(Hotel).delete()
        session.query(Event).delete()
        session.commit()
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db, monkeypatch):
    """FastAPI client wired to our test DB session."""
    from app.routers.search import get_db

    app = create_app()

    def _override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)
