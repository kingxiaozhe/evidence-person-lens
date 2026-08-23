#!/usr/bin/env python3
"""Offline validation for the Evidence Person Lens package."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = (
    "SKILL.md",
    "README.md",
    "LICENSE",
    "manifest.json",
    "agents/openai.yaml",
    "agents/interface.yaml",
    "evals/trigger-cases.json",
    "evals/semantic-config.json",
    "references/evidence-protocol.md",
    "references/profile-framework.md",
    "references/report-structure.md",
)
FORBIDDEN_PATTERNS = (
    r"/Users/[^/\s]+",
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"(?i)(?:api[_-]?key|secret|token)\s*[:=]\s*['\"][^'\"]+",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Package root")
    args = parser.parse_args()
    root = args.root.resolve()
    errors: list[str] = []

    for relative_path in REQUIRED_FILES:
        if not (root / relative_path).is_file():
            errors.append(f"missing required file: {relative_path}")

    skill_file = root / "SKILL.md"
    if skill_file.is_file():
        skill = skill_file.read_text(encoding="utf-8")
        if not skill.startswith("---\n"):
            errors.append("SKILL.md must begin with YAML frontmatter")
        for marker in ("name:", "description:", "## Route", "## Output contract", "## Boundaries"):
            if marker not in skill:
                errors.append(f"SKILL.md missing marker: {marker}")

    manifest_file = root / "manifest.json"
    if manifest_file.is_file():
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            errors.append(f"manifest.json is invalid JSON: {error.msg}")
        else:
            for key in ("name", "version", "owner", "status"):
                if not manifest.get(key):
                    errors.append(f"manifest.json missing value: {key}")

    cases_file = root / "evals/trigger-cases.json"
    if cases_file.is_file():
        try:
            cases = json.loads(cases_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            errors.append(f"trigger cases are invalid JSON: {error.msg}")
        else:
            if len(cases.get("should_trigger", [])) < 3 or len(cases.get("should_not_trigger", [])) < 3:
                errors.append("trigger cases need at least three positive and three negative examples")

    for path in root.rglob("*"):
        relative_path = path.relative_to(root).as_posix()
        if (
            not path.is_file()
            or ".git" in path.parts
            or relative_path == "scripts/validate_package.py"
            or path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif"}
        ):
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in FORBIDDEN_PATTERNS:
            if re.search(pattern, content):
                errors.append(f"forbidden local path or credential-like content: {relative_path}")
                break

    if errors:
        print("Package validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Package validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
