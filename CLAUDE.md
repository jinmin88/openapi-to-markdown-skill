# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install (editable mode with dev deps)
pip install -e ".[dev]"

# Run all tests
pytest

# Run a single test file
pytest tests/test_parser.py

# Run a specific test
pytest tests/test_parser.py::test_parse_metadata

# Lint
ruff check .

# CLI usage
python3 -m openapi2md --name "Name" --file spec.json
python3 -m openapi2md --name "Name" --url "https://..." --no-verify-ssl
```

## Architecture

5-stage pipeline: **fetch -> parse -> generate -> write -> validate**

```
URL/File  -->  fetcher (raw JSON dict)  -->  parser (API Pydantic model)  -->  generator ({path: markdown})  -->  writer (files on disk)
```

### Module responsibilities

- **`models.py`** — Pydantic v2 data models. `API` is the top-level model. `SchemaField` is recursive (has `properties`). Every file-bearing model (`Endpoint`, `SchemaDefinition`, `Tag`) carries a `filename` attribute computed during parsing.
- **`fetcher.py`** — Downloads or reads raw JSON. Validates OpenAPI version (3.x only, rejects Swagger 2.0). Raises `FetchError`.
- **`parser.py`** — The most complex module. Converts raw dict to `API` model. Handles `$ref` resolution (JSON Pointer walk with circular detection, depth limit 50), `allOf` flattening, `oneOf`/`anyOf` as variant types, path+operation parameter merging, auto-tag grouping by path prefix. Contains `sanitize_filename()` for converting paths to safe filenames.
- **`generator.py`** — Pure functions that return markdown strings (no I/O). `generate_all()` orchestrates and returns `dict[str, str]` mapping relative paths to content. All `@file.md` references use paths relative to the containing file's depth.
- **`writer.py`** — Writes files to disk. `validate_references()` is the post-write correctness check that scans every `@file.md` pattern and verifies the target exists.
- **`__main__.py`** — CLI entry point wiring the pipeline together via argparse.

### Key design decisions

- No external OpenAPI libraries — hand-rolled parsing against raw dicts
- Generator receives fully-expanded models (all `$ref` resolved in parser)
- `@file.md` references are bare text (not markdown links) — intentional for AI context loading
- `--compact` flag skips `endpoints/` and `schemas/` directories entirely

## Tests

51 tests in `tests/`, organized one-to-one with source modules. `conftest.py` provides `petstore_raw` (fixture JSON) and `petstore_api` (parsed model) fixtures. Test fixture at `tests/fixtures/petstore.json` is a complete OpenAPI 3.0.3 spec with 5 endpoints, 3 schemas, 2 security schemes.
