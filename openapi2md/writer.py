from __future__ import annotations

import re
import sys
from pathlib import Path


def write_output(
    files: dict[str, str],
    output_dir: Path,
    system_name: str,
) -> Path:
    """Write all generated files to disk. Creates directories as needed.

    Returns the output directory path.
    """
    base = output_dir / system_name

    # Warn if directory already exists
    if base.exists():
        print(f"Warning: {base} already exists, overwriting files.", file=sys.stderr)

    # Ensure subdirectories exist
    dirs = {"tags", "endpoints", "schemas"}
    for d in dirs:
        base.joinpath(d).mkdir(parents=True, exist_ok=True)

    # Write each file
    for rel_path, content in files.items():
        file_path = base / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")

    return base


# Pattern to match @file.md references: @path/to/file.md or @file.md
_REF_PATTERN = re.compile(r"@((?:\.\./)*(?:\w+/)*[\w.-]+\.md)")


def validate_references(output_dir: Path) -> list[str]:
    """Post-write validation: check every @file.md reference resolves.

    Returns list of broken references (empty = success).
    """
    broken: list[str] = []

    for md_file in output_dir.rglob("*.md"):
        content = md_file.read_text(encoding="utf-8")
        for match in _REF_PATTERN.finditer(content):
            ref_path = match.group(1)
            # Resolve relative to the file containing the reference
            resolved = (md_file.parent / ref_path).resolve()
            if not resolved.exists():
                broken.append(f"{md_file.relative_to(output_dir)}: {ref_path}")

    return broken
