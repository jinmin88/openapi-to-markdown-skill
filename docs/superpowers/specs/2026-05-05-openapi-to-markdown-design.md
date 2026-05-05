# OpenAPI to Markdown — Design Spec

## Problem

When integrating with third-party APIs, developers need to understand the API surface quickly. Full OpenAPI JSON files are large, hard to read, and wasteful to load into AI context windows. We need a tool that converts OpenAPI specs into a structured set of small markdown files with progressive-loading links (`@file.md`) that AI tools like Claude Code can load on demand.

## Goal

A Python CLI tool that takes a system name and an OpenAPI JSON URL (or local file), parses the spec, and outputs a directory of markdown files optimized for AI context consumption with progressive loading.

## Input

Two invocation modes:

1. **URL mode**: `python openapi2md.py --name "Stripe" --url "https://api.stripe.com/v1/openapi.json"`
2. **File mode**: `python openapi2md.py --name "Stripe" --file ./stripe-openapi.json`

Output directory defaults to `./output/{system_name}/`, overridable via `--output`.

### Supported OpenAPI Versions

- OpenAPI 3.0.x
- OpenAPI 3.1.x

Swagger 2.0 is not supported.

## Output Structure

```
output/{system_name}/
├── index.md                    # System overview + all API quick reference
├── auth.md                     # Authentication details (from securitySchemes)
├── tags/
│   ├── users.md                # Endpoints summary for "users" tag
│   ├── orders.md               # Endpoints summary for "orders" tag
│   └── ...
├── endpoints/
│   ├── GET_users.md            # Full detail for GET /users
│   ├── POST_users.md           # Full detail for POST /users
│   ├── GET_users_{id}.md       # Path parameters encoded in filename
│   └── ...
└── schemas/
    ├── User.md                 # Shared schema definition
    ├── Order.md
    └── ...
```

## File Content Formats

All `@file.md` references use paths relative to the file they appear in. For example, `index.md` uses `@endpoints/GET_users.md`, while `tags/users.md` uses `@../endpoints/GET_users.md`.

### `index.md` — System Overview

````markdown
# {System Name} API

- **Base URL**: `https://api.example.com/v1`
- **Auth**: Bearer Token (see @auth.md)
- **OpenAPI Version**: 3.0.3

## API Tags

| Tag | Description | Endpoints |
|-----|-------------|-----------|
| users | User management | @tags/users.md (5 endpoints) |
| orders | Order processing | @tags/orders.md (12 endpoints) |

## All Endpoints (Quick Reference)

| Method | Path | Summary | Detail |
|--------|------|---------|--------|
| GET | /users | List users | @endpoints/GET_users.md |
| POST | /users | Create user | @endpoints/POST_users.md |
| GET | /users/{id} | Get user | @endpoints/GET_users_{id}.md |
````

### `tags/{tag}.md` — Tag-level Summary

```markdown
# Tag: users

User management endpoints.

| Method | Path | Summary | Detail |
|--------|------|---------|--------|
| GET | /users | List users | @../endpoints/GET_users.md |
| POST | /users | Create user | @../endpoints/POST_users.md |
```

### `endpoints/{method}_{path}.md` — Single Endpoint Detail

```markdown
# POST /users

Create a new user.

## Parameters

| Name | In | Type | Required | Description |
|------|-----|------|----------|-------------|
| X-Request-Id | header | string | false | Custom request ID |

## Request Body (`application/json`)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | true | User's full name |
| email | string | true | @../schemas/Email.md |

> Full schema: @../schemas/CreateUserRequest.md

## Responses

| Status | Description | Schema |
|--------|-------------|--------|
| 201 | User created | @../schemas/User.md |
| 400 | Validation error | @../schemas/Error.md |
| 401 | Unauthorized | See @../auth.md |
```

### `schemas/{name}.md` — Schema Definition

```markdown
# Schema: User

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier |
| name | string | Full name |
| email | string | Email address |
| created_at | string (date-time) | Creation timestamp |
```

### `auth.md` — Authentication

Auto-generated from `components.securitySchemes`. Describes auth type, token acquisition, required headers/params.

## Architecture

### Module Layout

```
openapi2md/
├── __main__.py          # CLI entry point (argparse)
├── fetcher.py           # Download/read OpenAPI JSON
├── parser.py            # Parse OpenAPI JSON into internal data structures
├── generator.py         # Convert data structures to markdown content
├── writer.py            # Write files to disk, create directory structure
└── models.py            # Pydantic data models (API, Endpoint, Schema, Tag)
```

### Data Flow

```
URL/File → fetcher (raw JSON) → parser (structured models) → generator (markdown strings) → writer (files on disk)
```

### Dependencies

- `httpx` — HTTP client (modern, supports async)
- `pydantic` — Data model validation (OpenAPI structures are complex)
- Python stdlib — `argparse`, `pathlib`, `json`, `re`

No heavy OpenAPI libraries (`prance`, `openapi-core`). We only need parsing and conversion.

## Edge Cases

### APIs Without Tags

- Auto-group by path prefix (`/users/*` → `users` tag)
- If no grouping possible, put everything in `tags/default.md`

### `$ref` Resolution

- Resolve all `$ref` references during the parser stage
- Generator receives fully-expanded data — no circular or broken references in output

### Large APIs (Stripe, GitHub scale)

- `index.md` stays compact: summary tables only, no inline details
- Each endpoint file targets a reasonable size (split response examples if exceeding ~200 lines)
- Optional `--compact` flag: generates only `index.md` + `tags/*.md`, skips individual endpoint files

### Error Handling

- URL fetch failure → clear error message with URL
- JSON parse failure → message indicating invalid OpenAPI document
- Unsupported version (Swagger 2.0) → message suggesting conversion tools
- Output directory exists → overwrite (warn user first)

## Filename Sanitization

OpenAPI paths contain special characters. Transformation rules:

- `/` → `_`
- `{}` → remove braces, keep content (`{id}` → `id`)
- Other non-alphanumeric → `_`
- Deduplicate with sequence numbers if collision occurs

## Success Criteria

1. Given any valid OpenAPI 3.x JSON URL or file, produces the complete directory structure
2. `index.md` stays under 500 lines for APIs with up to 200 endpoints
3. Every `@file.md` reference resolves to an existing file
4. Total output size is significantly smaller than the original JSON
5. Works as a simple `pip install` + CLI command
