from __future__ import annotations

from openapi2md.generator import generate_all, generate_index, generate_auth, generate_tag_page, generate_endpoint_page, generate_schema_page


def test_generate_index(petstore_api):
    content = generate_index(petstore_api)
    assert "# Petstore API API" in content
    assert "**Base URL**: `https://petstore.example.com/v1`" in content
    assert "@auth.md" in content
    assert "## API Tags" in content
    assert "@tags/pets.md" in content
    assert "@tags/store.md" in content
    assert "## All Endpoints (Quick Reference)" in content
    assert "@endpoints/GET_pets.md" in content


def test_generate_auth(petstore_api):
    content = generate_auth(petstore_api.security_schemes, petstore_api)
    assert "# Authentication" in content
    assert "bearerAuth" in content
    assert "apiKey" in content
    assert "JWT" in content
    assert "X-API-Key" in content


def test_generate_auth_empty(petstore_api):
    content = generate_auth([], petstore_api)
    assert "No authentication required" in content


def test_generate_tag_page(petstore_api):
    pets_tag = next(t for t in petstore_api.tags if t.name == "pets")
    content = generate_tag_page(pets_tag)
    assert "# Tag: pets" in content
    assert "Pet operations" in content
    assert "@../endpoints/GET_pets.md" in content
    assert "@../endpoints/POST_pets.md" in content


def test_generate_endpoint_page(petstore_api):
    ep = next(e for e in petstore_api.endpoints if e.method == "POST" and e.path == "/pets")
    content = generate_endpoint_page(ep)
    assert "# POST /pets" in content
    assert "## Request Body" in content
    assert "@../schemas/newpet.md" in content
    assert "## Responses" in content
    assert "@../schemas/pet.md" in content


def test_generate_endpoint_page_with_params(petstore_api):
    ep = next(e for e in petstore_api.endpoints if e.method == "GET" and e.path == "/pets")
    content = generate_endpoint_page(ep)
    assert "## Parameters" in content
    assert "limit" in content
    assert "X-Request-Id" in content


def test_generate_schema_page(petstore_api):
    pet = next(s for s in petstore_api.schemas if s.name == "Pet")
    content = generate_schema_page(pet)
    assert "# Schema: Pet" in content
    assert "| id |" in content
    assert "| name |" in content


def test_generate_all_keys(petstore_api):
    files = generate_all(petstore_api)
    assert "index.md" in files
    assert "auth.md" in files
    assert "tags/pets.md" in files
    assert "tags/store.md" in files
    assert "endpoints/GET_pets.md" in files
    assert "endpoints/POST_pets.md" in files
    assert "schemas/pet.md" in files
    assert "schemas/newpet.md" in files
    assert "schemas/error.md" in files


def test_generate_all_compact(petstore_api):
    files = generate_all(petstore_api, compact=True)
    assert "index.md" in files
    assert "auth.md" in files
    assert "tags/pets.md" in files
    # No endpoint or schema files in compact mode
    assert not any(k.startswith("endpoints/") for k in files)
    assert not any(k.startswith("schemas/") for k in files)


def test_index_under_500_lines(petstore_api):
    content = generate_index(petstore_api)
    assert len(content.splitlines()) < 500
