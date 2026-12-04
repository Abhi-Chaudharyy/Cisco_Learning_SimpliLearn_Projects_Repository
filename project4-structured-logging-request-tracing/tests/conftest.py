from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import models  # noqa: F401  (registers tables on Base.metadata)
from app.db.database import Base
from app.logging_config import configure_logging

# Configure before any logger is first used, so cached loggers get the JSON pipeline.
configure_logging()


@pytest.fixture
def session_factory(tmp_path) -> Iterator[sessionmaker[Session]]:
    # Every test gets its own SQLite file; the real netpulse.db is never touched.
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test_netpulse.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()
