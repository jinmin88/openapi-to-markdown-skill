from __future__ import annotations

from .models import (
    API,
    Endpoint,
    SchemaDefinition,
    SchemaField,
    SecurityScheme,
    Tag,
)


def generate_index(api: API) -> str:
    """Generate index.md content."""
    lines: list[str] = []

    lines.append(f"# {api.title} API")
    lines.append("")
    if api.base_url:
        lines.append(f"- **Base URL**: `{api.base_url}`")
    if api.security_schemes:
        lines.append(f"- **Auth**: See @auth.md")
    lines.append(f"- **OpenAPI Version**: {api.openapi_version}")
    lines.append("")

    # API Tags table
    if api.tags:
        lines.append("## API Tags")
        lines.append("")
        lines.append("| Tag | Description | Endpoints |")
        lines.append("|-----|-------------|-----------|")
        for tag in api.tags:
            desc = tag.description or ""
            lines.append(f"| {tag.name} | {desc} | @tags/{tag.filename} ({len(tag.endpoints)} endpoints) |")
        lines.append("")

    # All Endpoints quick reference table
    lines.append("## All Endpoints (Quick Reference)")
    lines.append("")
    lines.append("| Method | Path | Summary | Detail |")
    lines.append("|--------|------|---------|--------|")
    for ep in api.endpoints:
        summary = ep.summary or ""
        lines.append(f"| {ep.method} | {ep.path} | {summary} | @endpoints/{ep.filename} |")

    return "\n".join(lines) + "\n"


def generate_auth(security_schemes: list[SecurityScheme], api: API) -> str:
    """Generate auth.md content."""
    lines: list[str] = []

    lines.append(f"# Authentication — {api.title}")
    lines.append("")

    if not security_schemes:
        lines.append("No authentication required.")
        return "\n".join(lines) + "\n"

    for scheme in security_schemes:
        lines.append(f"## {scheme.name}")
        lines.append("")
        lines.append(f"- **Type**: {scheme.type}")

        if scheme.type == "http":
            lines.append(f"- **Scheme**: {scheme.scheme}")
            if scheme.bearer_format:
                lines.append(f"- **Bearer Format**: {scheme.bearer_format}")
        elif scheme.type == "apiKey":
            lines.append(f"- **Name**: {scheme.key_name}")
            lines.append(f"- **Location**: {scheme.location}")
        elif scheme.type == "oauth2":
            if scheme.flows:
                for flow_name, flow in scheme.flows.items():
                    lines.append(f"- **Flow**: {flow_name}")
                    if "authorizationUrl" in flow:
                        lines.append(f"  - **Authorization URL**: {flow['authorizationUrl']}")
                    if "tokenUrl" in flow:
                        lines.append(f"  - **Token URL**: {flow['tokenUrl']}")
                    if "scopes" in flow:
                        lines.append("  - **Scopes**:")
                        for scope, scope_desc in flow["scopes"].items():
                            lines.append(f"    - `{scope}`: {scope_desc}")
        elif scheme.type == "openIdConnect":
            if scheme.open_id_connect_url:
                lines.append(f"- **OpenID Connect URL**: {scheme.open_id_connect_url}")

        if scheme.description:
            lines.append("")
            lines.append(scheme.description)
        lines.append("")

    return "\n".join(lines) + "\n"


def generate_tag_page(tag: Tag) -> str:
    """Generate tags/{name}.md content."""
    lines: list[str] = []

    lines.append(f"# Tag: {tag.name}")
    lines.append("")
    if tag.description:
        lines.append(tag.description)
        lines.append("")

    lines.append("| Method | Path | Summary | Detail |")
    lines.append("|--------|------|---------|--------|")
    for ep in tag.endpoints:
        summary = ep.summary or ""
        lines.append(f"| {ep.method} | {ep.path} | {summary} | @../endpoints/{ep.filename} |")

    return "\n".join(lines) + "\n"


def _render_field_type(field: SchemaField) -> str:
    """Render a field type string, including array notation."""
    if field.items_type:
        return f"array<{field.items_type}>"
    return field.type


def generate_endpoint_page(endpoint: Endpoint) -> str:
    """Generate endpoints/{name}.md content."""
    lines: list[str] = []

    deprecated = " (deprecated)" if endpoint.deprecated else ""
    lines.append(f"# {endpoint.method} {endpoint.path}{deprecated}")
    lines.append("")

    if endpoint.summary:
        lines.append(endpoint.summary)
        lines.append("")

    # Parameters table
    if endpoint.parameters:
        lines.append("## Parameters")
        lines.append("")
        lines.append("| Name | In | Type | Required | Description |")
        lines.append("|------|-----|------|----------|-------------|")
        for param in endpoint.parameters:
            ptype = param.schema_type or ""
            desc = param.description or ""
            lines.append(f"| {param.name} | {param.location} | {ptype} | {param.required} | {desc} |")
        lines.append("")

    # Request Body
    if endpoint.request_body:
        rb = endpoint.request_body
        lines.append(f"## Request Body (`{rb.content_type}`)")
        lines.append("")

        if rb.fields:
            lines.append("| Field | Type | Required | Description |")
            lines.append("|-------|------|----------|-------------|")
            for field in rb.fields:
                ftype = _render_field_type(field)
                desc = field.description or ""
                if field.schema_ref:
                    desc = f"@../schemas/{field.schema_ref.lower()}.md"
                elif field.items_ref:
                    desc = f"@../schemas/{field.items_ref.lower()}.md"
                lines.append(f"| {field.name} | {ftype} | {field.required} | {desc} |")
            lines.append("")

        if rb.schema_ref:
            lines.append(f"> Full schema: @../schemas/{rb.schema_ref.lower()}.md")
            lines.append("")

    # Responses table
    if endpoint.responses:
        lines.append("## Responses")
        lines.append("")
        lines.append("| Status | Description | Schema |")
        lines.append("|--------|-------------|--------|")
        for resp in endpoint.responses:
            schema_col = ""
            if resp.schema_ref:
                schema_col = f"@../schemas/{resp.schema_ref.lower()}.md"
            elif resp.status_code == "401":
                schema_col = "See @../auth.md"
            desc = resp.description or ""
            lines.append(f"| {resp.status_code} | {desc} | {schema_col} |")

    return "\n".join(lines) + "\n"


def generate_schema_page(schema: SchemaDefinition) -> str:
    """Generate schemas/{name}.md content."""
    lines: list[str] = []

    lines.append(f"# Schema: {schema.name}")
    lines.append("")

    if schema.description:
        lines.append(schema.description)
        lines.append("")

    if schema.fields:
        lines.append("| Field | Type | Description |")
        lines.append("|-------|------|-------------|")
        for field in schema.fields:
            ftype = _render_field_type(field)
            desc = field.description or ""
            # Add link for referenced schemas
            if field.schema_ref:
                desc = f"@../schemas/{field.schema_ref.lower()}.md" if not desc else f"{desc} (@../schemas/{field.schema_ref.lower()}.md)"
            elif field.items_ref:
                desc = f"@../schemas/{field.items_ref.lower()}.md" if not desc else f"{desc} (@../schemas/{field.items_ref.lower()}.md)"
            lines.append(f"| {field.name} | {ftype} | {desc} |")

    return "\n".join(lines) + "\n"


def generate_all(api: API, compact: bool = False) -> dict[str, str]:
    """Generate all markdown files. Returns {relative_path: content}.

    If compact=True, skip individual endpoint and schema files.
    """
    files: dict[str, str] = {}

    # index.md
    files["index.md"] = generate_index(api)

    # auth.md
    files["auth.md"] = generate_auth(api.security_schemes, api)

    # tags/*.md
    for tag in api.tags:
        files[f"tags/{tag.filename}"] = generate_tag_page(tag)

    if not compact:
        # endpoints/*.md
        for ep in api.endpoints:
            files[f"endpoints/{ep.filename}"] = generate_endpoint_page(ep)

        # schemas/*.md
        for schema in api.schemas:
            files[f"schemas/{schema.filename}"] = generate_schema_page(schema)

    return files
