from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.api.app import create_app
from tests.db.impl_fixture import Stepped, impl_clock, impl_template, impl_url

__all__ = ["impl_clock", "impl_template", "impl_url"]


@pytest.fixture
def app_client(impl_url: str, impl_clock: Stepped, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient]:
    """The API over a fresh database, with one browser's cookie jar."""
    monkeypatch.setenv("DATABASE_URL", impl_url)
    with TestClient(create_app(impl_clock), base_url="https://testserver") as client:
        yield client
