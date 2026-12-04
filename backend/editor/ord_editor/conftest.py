# Copyright 2024 Open Reaction Database Project Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import os
import re
import time

import pytest
from alembic import command
from alembic.config import Config
from faker import Faker
from fastapi.testclient import TestClient
from ord_schema.proto.reaction_pb2 import Reaction
from pydantic import SecretStr
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy_utils import create_database, database_exists, drop_database

from ord_editor.service_api.main import app
from ord_editor.service_api.models import (
    BaseModel,
    DatasetModel,
    GroupModel,
    ReactionModel,
    TemplateModel,
    UserGroupsMembershipModel,
    UserModel,
)
from ord_editor.service_api.services.auth0 import verify_access_token
from ord_editor.service_api.services.postgresql import get_db_session
from ord_editor.service_api.settings import RuntimeSettings

fake = Faker()

# Written out rather than imported from the code under test: it pins the shape that
# ord-schema's submission update step recognizes as an editor placeholder.
_PLACEHOLDER_REACTION_ID_RE = re.compile("editor-[0-9a-f]{32}")


def is_placeholder_reaction_id(reaction_id: str) -> bool:
    """Returns True if ``reaction_id`` has the shape of an editor placeholder."""
    return _PLACEHOLDER_REACTION_ID_RE.fullmatch(reaction_id) is not None


def _testdata_path(filename: str):
    # base_dir is ord_editor/service_api; testdata lives at ord_editor/testdata.
    return RuntimeSettings.base_dir.parent / "testdata" / filename


def read_testdata_text(filename: str) -> str:
    """Read a test-data file as text (sync helper; keeps file I/O out of async tests)."""
    with open(_testdata_path(filename), encoding="utf-8") as fd:
        return fd.read()


def read_testdata_bytes(filename: str) -> bytes:
    """Read a test-data file as bytes (sync helper; keeps file I/O out of async tests)."""
    with open(_testdata_path(filename), "rb") as fd:
        return fd.read()


def _worker_test_dsn() -> str:
    """Return a per-xdist-worker test database URL so parallel workers don't share state.

    pytest-xdist runs each worker in its own process. The autouse ``clear_database`` fixture
    TRUNCATEs every table before each test, so without isolation concurrent workers would wipe
    each other's data mid-test. Suffix the database name with the worker id (``gw0``, ``gw1``,
    …); a plain (non-``-n``) ``pytest`` run has no worker id and uses the base DSN unchanged.

    Returns:
        The ``pg_test_dsn`` with the database name suffixed by ``PYTEST_XDIST_WORKER`` when set.
    """
    url = make_url(RuntimeSettings.pg_test_dsn)
    if url.database is None:
        raise RuntimeError(
            f"pg_test_dsn must name a database: {RuntimeSettings.pg_test_dsn!r}"
        )
    worker = os.getenv("PYTEST_XDIST_WORKER")
    if worker:
        url = url.set(database=f"{url.database}_{worker}")
    # hide_password=False keeps the credential that str(url) would mask as "***".
    return url.render_as_string(hide_password=False)


def _recreate_test_database(dsn: str, attempts: int = 5, delay: float = 0.5) -> None:
    """Create a fresh database for ``dsn``, dropping any leftover one first.

    Dropping a database left behind by a crashed run avoids a stale/partial schema failing the
    migration below. Concurrent xdist workers each issue ``CREATE DATABASE`` (which clones
    ``template1``); Postgres rejects the clone while another worker is using ``template1``
    (SQLSTATE 55006, raised as ``OperationalError``), so retry a few times.

    Args:
        dsn: Target database URL to (re)create.
        attempts: Maximum create attempts before giving up.
        delay: Seconds to wait between attempts.

    Raises:
        OperationalError: If every attempt fails (re-raised from the last attempt).
    """
    for attempt in range(attempts):
        try:
            if database_exists(dsn):
                drop_database(dsn)
            create_database(dsn)
            return
        except OperationalError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)


TEST_DSN = _worker_test_dsn()

pg_engine = create_async_engine(TEST_DSN)
db_session_maker = async_sessionmaker(
    pg_engine, expire_on_commit=False, autocommit=False, autoflush=False
)

# Reused across every clear_database call instead of building a new engine per test.
sync_engine = create_engine(TEST_DSN)
# Single statement clears every table once per test; CASCADE handles FK order.
_truncate_all_tables = text(
    "TRUNCATE TABLE "
    + ", ".join(f'"{table.name}"' for table in BaseModel.metadata.sorted_tables)
    + " CASCADE"
)


async def _test_db_session():
    async with db_session_maker() as session:
        yield session


@pytest.fixture
async def test_db_session():
    async with db_session_maker() as session:
        yield session


async def mock_validate_reactions_task(*args, **kwargs):
    pass


@pytest.fixture(autouse=True)
def download_link_secret(monkeypatch):
    monkeypatch.setattr(
        RuntimeSettings, "download_link_secret", SecretStr("test download link secret")
    )


@pytest.fixture(autouse=True)
def override_validate_reactions_task(monkeypatch):
    monkeypatch.setattr(
        "ord_editor.service_api.resources.v1.datasets.validate_dataset_reactions",
        mock_validate_reactions_task,
    )


@pytest.fixture(autouse=True)
async def override_engine(monkeypatch):
    monkeypatch.setattr(
        "ord_editor.service_api.services.postgresql.pg_engine", pg_engine
    )
    test_session_maker = async_sessionmaker(
        pg_engine, expire_on_commit=False, autoflush=False, autocommit=False
    )
    monkeypatch.setattr(
        "ord_editor.service_api.services.postgresql.db_session_maker",
        test_session_maker,
    )


@pytest.fixture
def api_client():
    app.dependency_overrides[get_db_session] = _test_db_session
    yield TestClient(app)
    app.dependency_overrides = {}


@pytest.fixture(scope="session", autouse=True)
def create_test_database():
    _recreate_test_database(TEST_DSN)

    alembic_cfg = Config(str(RuntimeSettings.base_dir.parent.parent / "alembic.ini"))
    alembic_cfg.set_main_option(
        "script_location", str(RuntimeSettings.base_dir.parent.parent / "migrations")
    )
    alembic_cfg.set_main_option("sqlalchemy.url", TEST_DSN)
    command.upgrade(alembic_cfg, "head")

    yield

    # drop_database() runs pg_terminate_backend on every other connection to this database
    # (both sync_engine's pool and the async pg_engine's pool) before issuing DROP, so neither
    # engine needs explicit disposal here.
    drop_database(TEST_DSN)


@pytest.fixture(autouse=True)
def clear_database():
    with sync_engine.begin() as conn:
        conn.execute(_truncate_all_tables)


@pytest.fixture
async def test_user(test_db_session):
    user = UserModel(
        email="utest@unit.com",
        external_id="utest_external_id",
        auth0_id="utest_auth0_id",
    )
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    return user


@pytest.fixture
async def mock_authenticated_user(test_db_session):
    user = UserModel(
        name=fake.name(),
        email=fake.email(),
        external_id=fake.uuid4(),
        auth0_id=fake.uuid4(),
        orcid_id=fake.uuid4(),
    )
    group = GroupModel(name="utest", owner_id=user.id)
    group_member = UserGroupsMembershipModel(user=user, group=group, role="admin")
    test_db_session.add_all([user, group, group_member])

    await test_db_session.commit()
    await test_db_session.refresh(user)

    def set_mock_user(new_user):
        nonlocal user
        user = new_user
        app.dependency_overrides[verify_access_token] = lambda: {"sub": user.auth0_id}

    app.dependency_overrides[verify_access_token] = lambda: {"sub": user.auth0_id}

    yield user, set_mock_user, group

    app.dependency_overrides.pop(verify_access_token, None)


async def create_test_dataset(db_session, mock_authenticated_user) -> DatasetModel:
    user, _, group = mock_authenticated_user
    dataset = DatasetModel(owner=user, groups=[group], name=fake.uuid4())
    db_session.add(dataset)
    await db_session.commit()
    return dataset


async def create_test_reaction(
    db_session, mock_authenticated_user, dataset, pb_reaction=None, is_valid=None
) -> ReactionModel:
    pb_reaction = pb_reaction or Reaction(reaction_id=fake.uuid4())
    user, *_ = mock_authenticated_user
    reaction = ReactionModel(
        pb_reaction_id=pb_reaction.reaction_id,
        dataset=dataset,
        owner=user,
        binpb=pb_reaction.SerializeToString(),
        is_valid=is_valid,
    )
    db_session.add(reaction)
    await db_session.commit()
    return reaction


async def create_test_user_with_group(test_db_session, role="admin"):
    user = UserModel(
        email=fake.email(),
        external_id=str(fake.uuid4()),
        auth0_id=str(fake.uuid4()),
        orcid_id=str(fake.uuid4()),
    )
    group = GroupModel(name=fake.word(), owner=user)
    group_member = UserGroupsMembershipModel(user=user, group=group, role=role)
    test_db_session.add_all([user, group, group_member])
    await test_db_session.commit()
    await test_db_session.refresh(user)
    return user, group


async def create_template(test_db_session, user_id):
    payload = {
        "binpb": Reaction(reaction_id=fake.name()).SerializeToString(),
        "name": fake.name(),
        "variables": fake.json(),
        "owner_id": user_id,
    }
    template = TemplateModel(**payload)
    test_db_session.add(template)
    await test_db_session.commit()
    await test_db_session.refresh(template)
    return template
