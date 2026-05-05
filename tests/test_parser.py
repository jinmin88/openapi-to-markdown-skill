from __future__ import annotations

from openapi2md.parser import parse_openapi


def test_parse_metadata(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    assert api.title == "Petstore API"
    assert api.version == "1.0.0"
    assert api.openapi_version == "3.0.3"
    assert api.base_url == "https://petstore.example.com/v1"


def test_parse_security_schemes(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    assert len(api.security_schemes) == 2

    bearer = next(s for s in api.security_schemes if s.name == "bearerAuth")
    assert bearer.type == "http"
    assert bearer.scheme == "bearer"
    assert bearer.bearer_format == "JWT"

    api_key = next(s for s in api.security_schemes if s.name == "apiKey")
    assert api_key.type == "apiKey"
    assert api_key.key_name == "X-API-Key"
    assert api_key.location == "header"


def test_parse_schemas(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    assert len(api.schemas) == 3

    pet = next(s for s in api.schemas if s.name == "Pet")
    assert pet.type == "object"
    field_names = [f.name for f in pet.fields]
    assert "id" in field_names
    assert "name" in field_names
    assert "tag" in field_names
    assert "status" in field_names

    # Check required field
    id_field = next(f for f in pet.fields if f.name == "id")
    assert id_field.required is True
    tag_field = next(f for f in pet.fields if f.name == "tag")
    assert tag_field.required is False


def test_parse_endpoints(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    assert len(api.endpoints) == 5

    methods = [(e.method, e.path) for e in api.endpoints]
    assert ("GET", "/pets") in methods
    assert ("POST", "/pets") in methods
    assert ("GET", "/pets/{petId}") in methods
    assert ("DELETE", "/pets/{petId}") in methods
    assert ("GET", "/store/inventory") in methods


def test_endpoint_parameters(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    get_pets = next(e for e in api.endpoints if e.method == "GET" and e.path == "/pets")
    param_names = [p.name for p in get_pets.parameters]
    assert "limit" in param_names
    assert "X-Request-Id" in param_names


def test_path_level_parameter_merge(petstore_raw: dict):
    """Path-level parameters (petId) should appear on all operations under that path."""
    api = parse_openapi(petstore_raw)
    get_pet = next(e for e in api.endpoints if e.method == "GET" and e.path == "/pets/{petId}")
    param_names = [p.name for p in get_pet.parameters]
    assert "petId" in param_names

    delete_pet = next(e for e in api.endpoints if e.method == "DELETE" and e.path == "/pets/{petId}")
    param_names = [p.name for p in delete_pet.parameters]
    assert "petId" in param_names


def test_endpoint_request_body(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    post_pets = next(e for e in api.endpoints if e.method == "POST" and e.path == "/pets")
    assert post_pets.request_body is not None
    assert post_pets.request_body.schema_ref == "NewPet"
    assert post_pets.request_body.required is True


def test_endpoint_responses(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    get_pets = next(e for e in api.endpoints if e.method == "GET" and e.path == "/pets")
    status_codes = [r.status_code for r in get_pets.responses]
    assert "200" in status_codes
    assert "default" in status_codes

    resp_200 = next(r for r in get_pets.responses if r.status_code == "200")
    # The response has an array schema, not a direct $ref to a named schema
    # So schema_ref should be None for the inline array
    assert resp_200.schema_ref is None


def test_endpoint_response_schema_ref(petstore_raw: dict):
    """Responses with direct $ref should have schema_ref set."""
    api = parse_openapi(petstore_raw)
    post_pets = next(e for e in api.endpoints if e.method == "POST" and e.path == "/pets")
    resp_201 = next(r for r in post_pets.responses if r.status_code == "201")
    assert resp_201.schema_ref == "Pet"


def test_group_by_tag(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    tag_names = [t.name for t in api.tags]
    assert "pets" in tag_names
    assert "store" in tag_names

    pets_tag = next(t for t in api.tags if t.name == "pets")
    assert len(pets_tag.endpoints) == 4  # GET/POST /pets, GET/DELETE /pets/{petId}

    store_tag = next(t for t in api.tags if t.name == "store")
    assert len(store_tag.endpoints) == 1


def test_auto_group_no_tags():
    """Endpoints without tags should be auto-grouped by path prefix."""
    raw = {
        "openapi": "3.0.3",
        "info": {"title": "Test", "version": "1.0.0"},
        "paths": {
            "/health": {"get": {"summary": "Health check"}},
            "/users": {"get": {"summary": "List users"}},
        },
    }
    api = parse_openapi(raw)
    tag_names = [t.name for t in api.tags]
    assert "health" in tag_names
    assert "users" in tag_names


def test_resolve_ref():
    """Test that $ref resolution works."""
    raw = {
        "openapi": "3.0.3",
        "info": {"title": "Test", "version": "1.0.0"},
        "components": {
            "schemas": {
                "Foo": {
                    "type": "object",
                    "properties": {
                        "bar": {"$ref": "#/components/schemas/Bar"},
                    },
                },
                "Bar": {
                    "type": "string",
                },
            }
        },
        "paths": {},
    }
    api = parse_openapi(raw)
    foo = next(s for s in api.schemas if s.name == "Foo")
    bar_field = next(f for f in foo.fields if f.name == "bar")
    assert bar_field.schema_ref == "Bar"


def test_endpoint_filenames(petstore_raw: dict):
    api = parse_openapi(petstore_raw)
    filenames = [e.filename for e in api.endpoints]
    assert "GET_pets.md" in filenames
    assert "POST_pets.md" in filenames
    assert "GET_pets_petid.md" in filenames
    assert "DELETE_pets_petid.md" in filenames
    assert "GET_store_inventory.md" in filenames
