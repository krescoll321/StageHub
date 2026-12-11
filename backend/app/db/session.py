import os
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def db_urls(raw: str) -> tuple[URL, URL]:
    """Sync (psycopg) and async (asyncpg) URLs from any Postgres address, local or from a host."""
    url = make_url(raw)
    query = dict(url.query)
    # asyncpg takes ssl=, not libpq's sslmode=, and has no channel_binding
    if "sslmode" in query:
        query["ssl"] = query.pop("sslmode")
    query.pop("channel_binding", None)
    return url.set(drivername="postgresql+psycopg"), url.set(drivername="postgresql+asyncpg", query=query)


DATABASE_URL, ASYNC_DATABASE_URL = db_urls(os.environ["DATABASE_URL"])

# sync: scripts, alembic, the solver
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(engine, expire_on_commit=False)

# async: FastAPI and FastAPI-Users (its adapter needs an AsyncSession)
async_engine = create_async_engine(ASYNC_DATABASE_URL)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False)


@contextmanager
def session_scope() -> Iterator[Session]:
    with SessionLocal() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session
