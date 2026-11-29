"""Configuration commune des tests.

- Rend le paquet `app` importable depuis la racine du dépôt.
- Pointe la base sur un fichier SQLite temporaire (ou sur `TEST_DATABASE_URL`)
  **avant** tout import de `app.core` (le moteur est créé à l'import).
- Fixture `api` : application FastAPI réelle, tables créées, utilisateurs de
  test avec jeton d'accès, sans lancer le cycle de vie (lifespan) du châssis.
"""

from __future__ import annotations

import asyncio
import itertools
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_DB_DIR = Path(tempfile.mkdtemp(prefix="st-h2o-tests-"))
# TEST_DATABASE_URL permet de rejouer la suite sur PostgreSQL (base jetable).
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or (
    f"sqlite+aiosqlite:///{(_DB_DIR / 'test.db').as_posix()}")
os.environ.setdefault("ENVIRONMENT", "test")


class UserClient:
    """Client HTTP authentifié au nom d'un utilisateur de test."""

    def __init__(self, client, user_id: int, token: str):
        self.client, self.id = client, user_id
        self.headers = {"Authorization": f"Bearer {token}"}

    def __getattr__(self, method: str):
        if method not in ("get", "post", "patch", "put", "delete"):
            raise AttributeError(method)

        def call(url: str, **kw: Any):
            return getattr(self.client, method)(url, headers=self.headers, **kw)

        return call


class Api:
    def __init__(self, client, session_factory):
        self.client, self._session = client, session_factory
        self._n = itertools.count(1)

    def user(self, role: str = "user") -> UserClient:
        from app.core.auth.security import create_access_token, hash_password
        from app.core.models import User, UserRole

        email = f"u{next(self._n)}-{os.getpid()}-{id(self)}@test.invalid"

        async def make() -> int:
            async with self._session() as db:
                u = User(email=email, hashed_password=hash_password("x" * 12), role=UserRole(role))
                db.add(u)
                await db.commit()
                return u.id

        uid = asyncio.run(make())
        return UserClient(self.client, uid, create_access_token(uid))

    def run_sync(self, fn):
        """Exécute `await fn(db)` dans une session de test."""

        async def go():
            async with self._session() as db:
                return await fn(db)

        return asyncio.run(go())


@pytest.fixture(scope="session")
def _app():
    from fastapi.testclient import TestClient
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
    from sqlalchemy.pool import NullPool

    import app.core.main as main
    from app.core.database import Base, get_db

    engine = create_async_engine(os.environ["DATABASE_URL"], poolclass=NullPool)

    async def create() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(create())
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)

    async def override_db():
        async with factory() as session:
            yield session

    main.app.dependency_overrides[get_db] = override_db
    yield TestClient(main.app), factory
    main.app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def api(_app) -> Api:
    client, factory = _app
    return Api(client, factory)
