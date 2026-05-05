from __future__ import annotations

import json
from pathlib import Path

import httpx


class FetchError(Exception):
    """Raised when fetching or reading an OpenAPI spec fails."""


def validate_openapi_version(raw: dict) -> None:
    """Validate the document is an OpenAPI 3.x spec (not Swagger 2.0)."""
    if "swagger" in raw and raw["swagger"].startswith("2"):
        raise FetchError(
            "Swagger 2.0 is not supported. Convert to OpenAPI 3.x first using tools like "
            "https://github.com/LucyBotInc/api-spec-converter"
        )
    openapi_val = raw.get("openapi", "")
    if not isinstance(openapi_val, str) or not openapi_val.startswith("3."):
        raise FetchError(
            f"Not a valid OpenAPI 3.x document. Expected 'openapi' field starting with '3.', "
            f"got: {openapi_val!r}"
        )


def fetch_from_url(url: str, *, verify_ssl: bool = True) -> dict:
    """Download OpenAPI JSON from a URL.

    Returns parsed dict. Raises FetchError on HTTP errors or invalid JSON.
    """
    try:
        response = httpx.get(url, timeout=30, follow_redirects=True, verify=verify_ssl)
        response.raise_for_status()
    except httpx.HTTPError as e:
        raise FetchError(f"Failed to fetch OpenAPI spec from {url}: {e}") from e

    try:
        raw = response.json()
    except json.JSONDecodeError as e:
        raise FetchError(f"Response from {url} is not valid JSON: {e}") from e

    validate_openapi_version(raw)
    return raw


def fetch_from_file(path: str | Path) -> dict:
    """Read OpenAPI JSON from a local file.

    Returns parsed dict. Raises FetchError on file errors or invalid JSON.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FetchError(f"File not found: {file_path}")

    try:
        text = file_path.read_text(encoding="utf-8")
    except OSError as e:
        raise FetchError(f"Failed to read {file_path}: {e}") from e

    try:
        raw = json.loads(text)
    except json.JSONDecodeError as e:
        raise FetchError(f"File {file_path} does not contain valid JSON: {e}") from e

    validate_openapi_version(raw)
    return raw
