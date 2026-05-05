from __future__ import annotations

from openapi2md.parser import sanitize_filename


def test_simple_path():
    assert sanitize_filename("/users") == "users"


def test_path_with_param():
    assert sanitize_filename("/users/{id}") == "users_id"


def test_nested_path_with_params():
    assert sanitize_filename("/users/{user_id}/posts") == "users_user_id_posts"


def test_multi_segment_path():
    assert sanitize_filename("/api/v2/search") == "api_v2_search"


def test_schema_name():
    assert sanitize_filename("UserCreateRequest") == "usercreaterequest"


def test_endpoint_filename():
    """Endpoint filenames are method + sanitized path."""
    result = f"GET_{sanitize_filename('/users/{id}')}"
    assert result == "GET_users_id"


def test_special_characters():
    assert sanitize_filename("/api/v1/data-export") == "api_v1_data_export"


def test_leading_trailing_slashes():
    assert sanitize_filename("///users///") == "users"


def test_empty_string():
    assert sanitize_filename("") == "unnamed"


def test_only_slashes():
    assert sanitize_filename("///") == "unnamed"


def test_root_path():
    assert sanitize_filename("/") == "unnamed"


def test_multiple_underscores_collapsed():
    assert sanitize_filename("/a///b") == "a_b"


def test_unicode_preserved_as_underscore():
    # Non-ASCII becomes underscore
    assert sanitize_filename("/café") == "caf"
