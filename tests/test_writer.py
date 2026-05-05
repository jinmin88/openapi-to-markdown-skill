from __future__ import annotations

from pathlib import Path

from openapi2md.writer import validate_references, write_output


def test_write_creates_directories(tmp_path: Path):
    files = {
        "index.md": "# Test\n",
        "auth.md": "# Auth\n",
        "tags/users.md": "# Users\n",
        "endpoints/GET_users.md": "# GET /users\n",
        "schemas/User.md": "# User\n",
    }
    result = write_output(files, tmp_path, "TestAPI")
    assert (result / "index.md").exists()
    assert (result / "auth.md").exists()
    assert (result / "tags" / "users.md").exists()
    assert (result / "endpoints" / "GET_users.md").exists()
    assert (result / "schemas" / "User.md").exists()


def test_write_creates_files_with_content(tmp_path: Path):
    files = {"index.md": "# Hello World\n"}
    result = write_output(files, tmp_path, "Test")
    content = (result / "index.md").read_text()
    assert content == "# Hello World\n"


def test_write_overwrites(tmp_path: Path):
    files = {"index.md": "# Version 1\n"}
    result = write_output(files, tmp_path, "Test")
    assert "Version 1" in (result / "index.md").read_text()

    # Write again with new content
    files2 = {"index.md": "# Version 2\n"}
    write_output(files2, tmp_path, "Test")
    assert "Version 2" in (result / "index.md").read_text()


def test_validate_references_all_valid(tmp_path: Path):
    files = {
        "index.md": "# Test\nSee @auth.md and @endpoints/GET_users.md\n",
        "auth.md": "# Auth\n",
        "endpoints/GET_users.md": "# GET /users\nSee @../schemas/User.md\n",
        "schemas/User.md": "# User\n",
    }
    result = write_output(files, tmp_path, "Test")
    broken = validate_references(result)
    assert broken == []


def test_validate_references_broken(tmp_path: Path):
    files = {
        "index.md": "# Test\nSee @nonexistent.md\n",
    }
    result = write_output(files, tmp_path, "Test")
    broken = validate_references(result)
    assert len(broken) == 1
    assert "nonexistent.md" in broken[0]
