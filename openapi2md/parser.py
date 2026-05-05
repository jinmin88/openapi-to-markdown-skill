from __future__ import annotations

import re
from collections import defaultdict

from .models import (
    API,
    Endpoint,
    Parameter,
    RequestBody,
    Response,
    SchemaDefinition,
    SchemaField,
    SecurityScheme,
    Tag,
)


def sanitize_filename(raw: str) -> str:
    """Convert an OpenAPI path or schema name into a safe filename.

    Steps: strip slashes, remove curly braces (keep contents), replace /
    with _, replace remaining non-alphanumeric with _, collapse multiple
    underscores, strip leading/trailing _, lowercase.
    """
    result = raw.strip("/")
    result = result.replace("{", "").replace("}", "")
    result = result.replace("/", "_")
    result = re.sub(r"[^a-zA-Z0-9_]", "_", result)
    result = re.sub(r"_+", "_", result)
    result = result.strip("_")
    result = result.lower()
    return result or "unnamed"


def resolve_ref(raw: dict, ref: str, seen: set[str] | None = None, depth: int = 0) -> dict:
    """Follow a JSON Pointer $ref within the raw document.

    Detects circular references and short-circuits. Raises on external refs.
    """
    if depth > 50:
        return {"$circular_ref": ref}
    if seen is None:
        seen = set()
    if ref in seen:
        return {"$circular_ref": ref}
    seen.add(ref)

    if not ref.startswith("#"):
        raise ValueError(f"External $ref not supported: {ref}")

    parts = ref.lstrip("#/").split("/")
    current = raw
    for part in parts:
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict):
            current = current[part]
        elif isinstance(current, list):
            current = current[int(part)]
        else:
            raise ValueError(f"Cannot resolve $ref path segment '{part}' in {ref}")

    # If the resolved value itself has a $ref, recurse
    if isinstance(current, dict) and "$ref" in current:
        return resolve_ref(raw, current["$ref"], seen, depth + 1)

    return current


def _parse_security_schemes(raw: dict) -> list[SecurityScheme]:
    """Parse components.securitySchemes into SecurityScheme models."""
    schemes = []
    raw_schemes = raw.get("components", {}).get("securitySchemes", {})
    if not raw_schemes:
        # Also check top-level for older structures
        raw_schemes = raw.get("securityDefinitions", {})
    for name, scheme in raw_schemes.items():
        # Resolve $ref if the scheme itself is a reference
        if "$ref" in scheme:
            scheme = resolve_ref(raw, scheme["$ref"])
        schemes.append(
            SecurityScheme(
                name=name,
                type=scheme.get("type", ""),
                scheme=scheme.get("scheme"),
                bearer_format=scheme.get("bearerFormat"),
                key_name=scheme.get("name"),
                location=scheme.get("in"),
                flows=scheme.get("flows"),
                open_id_connect_url=scheme.get("openIdConnectUrl"),
                description=scheme.get("description"),
            )
        )
    return schemes


def _parse_schema_fields(
    schema: dict,
    raw: dict,
    required_fields: set[str] | None = None,
    seen: set[str] | None = None,
    depth: int = 0,
) -> list[SchemaField]:
    """Parse a schema object's properties into SchemaField list."""
    if required_fields is None:
        required_fields = set(schema.get("required", []))
    if depth > 10:
        return []

    fields = []

    # Handle allOf: merge all sub-schemas
    if "allOf" in schema:
        for sub in schema["allOf"]:
            resolved = sub
            if "$ref" in sub:
                resolved = resolve_ref(raw, sub["$ref"], seen=set() if seen is None else seen.copy())
            fields.extend(_parse_schema_fields(resolved, raw, required_fields, seen, depth + 1))
        return fields

    properties = schema.get("properties", {})
    if not properties:
        return fields

    for prop_name, prop_schema in properties.items():
        resolved = prop_schema
        if "$ref" in prop_schema:
            ref_name = prop_schema["$ref"].split("/")[-1]
            resolved = resolve_ref(raw, prop_schema["$ref"], seen=set() if seen is None else seen.copy())
            if "$circular_ref" in resolved:
                fields.append(
                    SchemaField(
                        name=prop_name,
                        type="(circular reference)",
                        required=prop_name in required_fields,
                        schema_ref=ref_name,
                    )
                )
                continue
        else:
            ref_name = None

        field_type = _get_field_type(resolved)
        is_required = prop_name in required_fields

        # Nested object properties
        nested_props = None
        if resolved.get("type") == "object" and "properties" in resolved:
            nested_required = set(resolved.get("required", []))
            nested_props = _parse_schema_fields(resolved, raw, nested_required, seen, depth + 1)

        # Handle oneOf/anyOf
        for composite_key in ("oneOf", "anyOf"):
            if composite_key in resolved:
                variants = []
                for variant in resolved[composite_key]:
                    if "$ref" in variant:
                        variants.append(variant["$ref"].split("/")[-1])
                    else:
                        variants.append(_get_field_type(variant))
                field_type = f"{composite_key}: {' | '.join(variants)}"
                break

        fields.append(
            SchemaField(
                name=prop_name,
                type=field_type,
                required=is_required,
                description=resolved.get("description"),
                schema_ref=ref_name,
                items_type=_get_items_type(resolved),
                items_ref=_get_items_ref(resolved),
                properties=nested_props,
            )
        )

    return fields


def _get_field_type(schema: dict) -> str:
    """Extract a human-readable type string from a schema."""
    if "type" not in schema:
        return "object"
    t = schema["type"]
    fmt = schema.get("format")
    if fmt:
        return f"{t} ({fmt})"
    return t


def _get_items_type(schema: dict) -> str | None:
    """Get the type of array items, if applicable."""
    items = schema.get("items", {})
    if not items:
        return None
    return _get_field_type(items)


def _get_items_ref(schema: dict) -> str | None:
    """Get the $ref name of array items, if applicable."""
    items = schema.get("items", {})
    if "$ref" in items:
        return items["$ref"].split("/")[-1]
    return None


def _parse_schemas(raw: dict) -> list[SchemaDefinition]:
    """Parse components.schemas into SchemaDefinition models."""
    schemas = []
    raw_schemas = raw.get("components", {}).get("schemas", {})
    for name, schema in raw_schemas.items():
        if "$ref" in schema:
            schema = resolve_ref(raw, schema["$ref"])
        fields = _parse_schema_fields(schema, raw)
        schemas.append(
            SchemaDefinition(
                name=name,
                description=schema.get("description"),
                type=schema.get("type", "object"),
                fields=fields,
                filename=sanitize_filename(name) + ".md",
            )
        )
    return schemas


def _parse_parameters(
    path_params: list[dict],
    operation_params: list[dict],
    raw: dict,
) -> list[Parameter]:
    """Parse and merge path-level and operation-level parameters."""
    merged: dict[str, Parameter] = {}

    # Path-level parameters first
    for p in path_params:
        param = _resolve_parameter(p, raw)
        key = f"{param.location}:{param.name}"
        merged[key] = param

    # Operation-level parameters override on conflict
    for p in operation_params:
        param = _resolve_parameter(p, raw)
        key = f"{param.location}:{param.name}"
        merged[key] = param

    return list(merged.values())


def _resolve_parameter(p: dict, raw: dict) -> Parameter:
    """Resolve a single parameter, handling $ref."""
    if "$ref" in p:
        p = resolve_ref(raw, p["$ref"])

    schema = p.get("schema", {})
    schema_ref = None
    if "$ref" in schema:
        schema_ref = schema["$ref"].split("/")[-1]
        schema = resolve_ref(raw, schema["$ref"])

    return Parameter(
        name=p.get("name", ""),
        location=p.get("in", ""),
        required=p.get("required", False),
        schema_type=_get_field_type(schema) if schema else None,
        description=p.get("description"),
        schema_ref=schema_ref,
    )


def _parse_request_body(body_raw: dict, raw: dict) -> RequestBody:
    """Parse a requestBody object."""
    if "$ref" in body_raw:
        body_raw = resolve_ref(raw, body_raw["$ref"])

    content = body_raw.get("content", {})

    # Prefer application/json
    content_type = "application/json"
    media_schema = None
    if "application/json" in content:
        media_schema = content["application/json"].get("schema")
    elif content:
        content_type = next(iter(content))
        media_schema = content[content_type].get("schema")

    if not media_schema:
        return RequestBody(
            content_type=content_type,
            required=body_raw.get("required", False),
            description=body_raw.get("description"),
        )

    schema_ref = None
    if "$ref" in media_schema:
        schema_ref = media_schema["$ref"].split("/")[-1]
        resolved_schema = resolve_ref(raw, media_schema["$ref"])
    else:
        resolved_schema = media_schema

    required_fields = set(resolved_schema.get("required", []))
    fields = _parse_schema_fields(resolved_schema, raw, required_fields)

    return RequestBody(
        content_type=content_type,
        required=body_raw.get("required", False),
        description=body_raw.get("description"),
        schema_ref=schema_ref,
        fields=fields,
    )


def _parse_responses(responses_raw: dict, raw: dict) -> list[Response]:
    """Parse a responses object into Response models."""
    responses = []
    for status_code, resp in responses_raw.items():
        if "$ref" in resp:
            resp = resolve_ref(raw, resp["$ref"])

        schema_ref = None
        content_types = []
        content = resp.get("content", {})
        if content:
            content_types = list(content.keys())
            # Prefer application/json
            media = content.get("application/json") or next(iter(content.values()))
            schema = media.get("schema", {})
            if "$ref" in schema:
                schema_ref = schema["$ref"].split("/")[-1]

        responses.append(
            Response(
                status_code=status_code,
                description=resp.get("description"),
                schema_ref=schema_ref,
                content_types=content_types,
            )
        )
    return responses


def _parse_endpoints(raw: dict) -> list[Endpoint]:
    """Parse all paths and HTTP methods into Endpoint models."""
    endpoints = []
    methods = {"get", "post", "put", "patch", "delete", "options", "head", "trace"}

    for path, path_item in raw.get("paths", {}).items():
        # Resolve path-level $ref
        if "$ref" in path_item:
            path_item = resolve_ref(raw, path_item["$ref"])

        path_level_params = path_item.get("parameters", [])

        for method in methods:
            operation = path_item.get(method)
            if not operation:
                continue

            operation_params = operation.get("parameters", [])
            parameters = _parse_parameters(path_level_params, operation_params, raw)

            request_body = None
            if "requestBody" in operation:
                request_body = _parse_request_body(operation["requestBody"], raw)

            responses = _parse_responses(operation.get("responses", {}), raw)

            filename = f"{method.upper()}_{sanitize_filename(path)}.md"

            endpoints.append(
                Endpoint(
                    method=method.upper(),
                    path=path,
                    summary=operation.get("summary"),
                    description=operation.get("description"),
                    operation_id=operation.get("operationId"),
                    tags=operation.get("tags", []),
                    parameters=parameters,
                    request_body=request_body,
                    responses=responses,
                    security=operation.get("security"),
                    deprecated=operation.get("deprecated", False),
                    filename=filename,
                )
            )

    # Deduplicate filenames
    _deduplicate_filenames(endpoints)

    return endpoints


def _deduplicate_filenames(items: list) -> None:
    """Ensure all filenames are unique by appending _2, _3, etc."""
    seen: dict[str, int] = {}
    for item in items:
        base = item.filename
        if base in seen:
            seen[base] += 1
            stem = base.removesuffix(".md")
            item.filename = f"{stem}_{seen[base]}.md"
        else:
            seen[base] = 1


def _group_endpoints_by_tag(
    endpoints: list[Endpoint], tag_defs: list[dict]
) -> list[Tag]:
    """Group endpoints into Tag objects.

    Uses explicit tags when available. Tagless endpoints are auto-grouped
    by first path segment. Root-level endpoints go to "default".
    """
    tag_descriptions = {t["name"]: t.get("description") for t in tag_defs}

    # Collect endpoints per tag
    tag_endpoints: dict[str, list[Endpoint]] = defaultdict(list)

    for ep in endpoints:
        if ep.tags:
            for tag_name in ep.tags:
                tag_endpoints[tag_name].append(ep)
        else:
            # Auto-group by first path segment
            segments = ep.path.strip("/").split("/")
            if segments and segments[0]:
                auto_tag = sanitize_filename(segments[0])
            else:
                auto_tag = "default"
            tag_endpoints[auto_tag].append(ep)

    tags = []
    seen_tags: set[str] = set()
    # Preserve order from tag definitions first
    for tag_def in tag_defs:
        name = tag_def["name"]
        if name in tag_endpoints:
            tags.append(
                Tag(
                    name=name,
                    description=tag_descriptions.get(name),
                    endpoints=tag_endpoints[name],
                    filename=sanitize_filename(name) + ".md",
                )
            )
            seen_tags.add(name)

    # Add any auto-grouped tags not in the definitions
    for name, eps in tag_endpoints.items():
        if name not in seen_tags:
            tags.append(
                Tag(
                    name=name,
                    description=tag_descriptions.get(name),
                    endpoints=eps,
                    filename=sanitize_filename(name) + ".md",
                )
            )
            seen_tags.add(name)

    return tags


def parse_openapi(raw: dict) -> API:
    """Parse raw OpenAPI JSON dict into an API model with all refs resolved."""
    info = raw.get("info", {})
    openapi_version = raw.get("openapi", "3.0.0")

    # Extract base URL from servers
    base_url = None
    servers = raw.get("servers", [])
    if servers:
        base_url = servers[0].get("url")

    security_schemes = _parse_security_schemes(raw)
    schemas = _parse_schemas(raw)
    endpoints = _parse_endpoints(raw)
    tag_defs = raw.get("tags", [])
    tags = _group_endpoints_by_tag(endpoints, tag_defs)

    return API(
        title=info.get("title", "Untitled API"),
        version=info.get("version", "0.0.0"),
        openapi_version=openapi_version,
        base_url=base_url,
        description=info.get("description"),
        security_schemes=security_schemes,
        tags=tags,
        endpoints=endpoints,
        schemas=schemas,
    )
