# openapi2md

Convert OpenAPI 3.x specs into a directory of markdown files optimized for AI context consumption with progressive-loading `@file.md` references.

## Install

```bash
pip install -e .
```

For development:

```bash
pip install -e ".[dev]"
```

## Usage

### From a URL

```bash
python -m openapi2md --name "Stripe" --url "https://api.stripe.com/v1/openapi.json"
```

### From a local file

```bash
python -m openapi2md --name "Stripe" --file ./stripe-openapi.json
```

### Options

| Flag | Required | Default | Description |
|------|----------|---------|-------------|
| `--name` | Yes | — | System name, used in titles and output directory |
| `--url` | One of `--url`/`--file` | — | URL to fetch OpenAPI JSON from |
| `--file` | One of `--url`/`--file` | — | Local file path to OpenAPI JSON |
| `--output` | No | `./output` | Base output directory |
| `--compact` | No | `false` | Generate only `index.md` + `tags/`, skip endpoint and schema files |

## Output Structure

```
output/{system_name}/
├── index.md              # System overview + API quick reference
├── auth.md               # Authentication details
├── tags/
│   ├── users.md          # Endpoints summary for "users" tag
│   └── ...
├── endpoints/
│   ├── GET_users.md      # Full detail for GET /users
│   ├── POST_users.md     # Full detail for POST /users
│   └── ...
└── schemas/
    ├── User.md           # Shared schema definition
    └── ...
```

All `@file.md` references use paths relative to the file they appear in and are validated after generation.

## Supported OpenAPI Versions

- OpenAPI 3.0.x
- OpenAPI 3.1.x

Swagger 2.0 is not supported.

## Running Tests

```bash
pytest
```
