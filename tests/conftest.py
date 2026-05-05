from __future__ import annotations

import json
from pathlib import Path

import pytest

from openapi2md.parser import parse_openapi

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def petstore_raw() -> dict:
    """The standard Petstore example as a dict."""
    with open(FIXTURES_DIR / "petstore.json") as f:
        return json.load(f)


@pytest.fixture
def petstore_api(petstore_raw: dict):
    """Fully parsed Petstore API model."""
    return parse_openapi(petstore_raw)
