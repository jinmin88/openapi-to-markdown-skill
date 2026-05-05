from __future__ import annotations

import json
import pytest

from openapi2md.fetcher import FetchError, fetch_from_file, validate_openapi_version


def test_validate_openapi_3_0():
    validate_openapi_version({"openapi": "3.0.3"})


def test_validate_openapi_3_1():
    validate_openapi_version({"openapi": "3.1.0"})


def test_reject_swagger_2():
    with pytest.raises(FetchError, match="Swagger 2.0"):
        validate_openapi_version({"swagger": "2.0"})


def test_reject_missing_openapi():
    with pytest.raises(FetchError, match="Not a valid OpenAPI"):
        validate_openapi_version({"info": {"title": "test"}})


def test_reject_wrong_version():
    with pytest.raises(FetchError, match="Not a valid OpenAPI"):
        validate_openapi_version({"openapi": "2.0"})


def test_fetch_from_file_success(tmp_path):
    data = {"openapi": "3.0.3", "info": {"title": "Test", "version": "1.0.0"}}
    f = tmp_path / "test.json"
    f.write_text(json.dumps(data))
    result = fetch_from_file(f)
    assert result["openapi"] == "3.0.3"


def test_fetch_from_file_not_found(tmp_path):
    with pytest.raises(FetchError, match="File not found"):
        fetch_from_file(tmp_path / "nonexistent.json")


def test_fetch_from_file_invalid_json(tmp_path):
    f = tmp_path / "bad.json"
    f.write_text("not json at all")
    with pytest.raises(FetchError, match="valid JSON"):
        fetch_from_file(f)


def test_fetch_from_url_success(httpx_mock):
    from openapi2md.fetcher import fetch_from_url

    data = {"openapi": "3.0.3", "info": {"title": "Test", "version": "1.0.0"}}
    httpx_mock.add_response(json=data)
    result = fetch_from_url("https://example.com/openapi.json")
    assert result["openapi"] == "3.0.3"


def test_fetch_from_url_http_error(httpx_mock):
    from openapi2md.fetcher import fetch_from_url
    import httpx

    httpx_mock.add_exception(httpx.HTTPStatusError(
        "Not Found", request=httpx.Request("GET", "https://example.com/404"),
        response=httpx.Response(404),
    ))
    with pytest.raises(FetchError, match="Failed to fetch"):
        fetch_from_url("https://example.com/404")
