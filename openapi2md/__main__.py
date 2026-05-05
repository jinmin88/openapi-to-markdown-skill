from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .fetcher import FetchError, fetch_from_file, fetch_from_url
from .generator import generate_all
from .parser import parse_openapi
from .writer import validate_references, write_output


def main() -> None:
    """CLI entry point. Parses args and runs the pipeline."""
    parser = argparse.ArgumentParser(
        prog="openapi2md",
        description="Convert OpenAPI 3.x specs to AI-optimized markdown files.",
    )
    parser.add_argument("--name", required=True, help="System name (used in titles and output directory)")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--url", help="URL to fetch OpenAPI JSON from")
    source.add_argument("--file", help="Local file path to OpenAPI JSON")
    parser.add_argument("--output", default="./output", help="Base output directory (default: ./output)")
    parser.add_argument("--compact", action="store_true", help="Generate only index + tags, skip endpoint/schema files")
    parser.add_argument("--no-verify-ssl", action="store_true", help="Skip SSL certificate verification")

    args = parser.parse_args()

    # Step 1: Fetch
    try:
        if args.url:
            raw = fetch_from_url(args.url, verify_ssl=not args.no_verify_ssl)
        else:
            raw = fetch_from_file(args.file)
    except FetchError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Step 2: Parse
    api = parse_openapi(raw)

    # Step 3: Generate
    files = generate_all(api, compact=args.compact)

    # Step 4: Write
    output_dir = Path(args.output)
    base = write_output(files, output_dir, args.name)

    # Step 5: Validate references
    broken = validate_references(base)
    if broken:
        print("Warning: broken @file.md references found:", file=sys.stderr)
        for ref in broken:
            print(f"  {ref}", file=sys.stderr)
        sys.exit(2)

    print(f"Generated {len(files)} files in {base}")


if __name__ == "__main__":
    main()
