#!/usr/bin/env python3
"""Candidate management CLI.

Operates on candidate data in candidates/<slug>/ relative to the project
root. All validation uses a lightweight JSON Schema implementation that
supports the subset of keywords used in the project schemas: type,
required, properties, additionalProperties, items, enum, pattern,
format, minLength, minItems, minimum, maximum, oneOf, const.

Exit codes:
    0  success
    1  usage error (bad arguments, unknown slug for show/validate)
    2  data error (file missing, invalid JSON, schema violation)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[4]
CANDIDATES_DIR = PROJECT_ROOT / "candidates"
SCHEMAS_DIR = PROJECT_ROOT / "schemas"

FILES_AND_SCHEMAS = {
    "profile.json": "profile.schema.json",
    "preferences.json": "preferences.schema.json",
    "screening-answers.json": "screening-answers.schema.json",
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
URI_RE = re.compile(r"^https?://[^\s]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_schema(name: str) -> dict:
    return load_json(SCHEMAS_DIR / name)


def _type_matches(value: Any, expected: str) -> bool:
    mapping = {
        "object": dict,
        "array": list,
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "null": type(None),
    }
    if expected not in mapping:
        return False
    if expected == "integer" and isinstance(value, bool):
        return False
    if expected == "number" and isinstance(value, bool):
        return False
    return isinstance(value, mapping[expected])


def _check_format(value: str, fmt: str) -> bool:
    if fmt == "email":
        return bool(EMAIL_RE.match(value))
    if fmt == "uri":
        return bool(URI_RE.match(value))
    if fmt == "date":
        return bool(DATE_RE.match(value))
    return True


def validate(instance: Any, schema: dict, path: str = "$") -> list[str]:
    """Return a list of error messages. Empty list means valid."""
    errors: list[str] = []

    if "oneOf" in schema:
        matched = 0
        sub_errors: list[list[str]] = []
        for sub in schema["oneOf"]:
            sub_err = validate(instance, sub, path)
            if not sub_err:
                matched += 1
            sub_errors.append(sub_err)
        if matched != 1:
            errors.append(
                f"{path}: value does not match exactly one of the allowed schemas "
                f"(matched {matched}); details: {sub_errors}"
            )
        return errors

    if "const" in schema and instance != schema["const"]:
        errors.append(
            f"{path}: expected constant {schema['const']!r}, got {instance!r}"
        )

    if "enum" in schema and instance not in schema["enum"]:
        errors.append(
            f"{path}: value {instance!r} is not one of {schema['enum']!r}"
        )

    if "type" in schema:
        expected = schema["type"]
        if isinstance(expected, list):
            if not any(_type_matches(instance, t) for t in expected):
                errors.append(
                    f"{path}: expected one of types {expected!r}, got {type(instance).__name__}"
                )
                return errors
        else:
            if not _type_matches(instance, expected):
                errors.append(
                    f"{path}: expected type {expected!r}, got {type(instance).__name__}"
                )
                return errors

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(
                f"{path}: string length {len(instance)} < minLength {schema['minLength']}"
            )
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(
                f"{path}: value {instance!r} does not match pattern {schema['pattern']!r}"
            )
        if "format" in schema and not _check_format(instance, schema["format"]):
            errors.append(
                f"{path}: value {instance!r} is not a valid {schema['format']}"
            )

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(
                f"{path}: value {instance} < minimum {schema['minimum']}"
            )
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(
                f"{path}: value {instance} > maximum {schema['maximum']}"
            )

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(
                f"{path}: array length {len(instance)} < minItems {schema['minItems']}"
            )
        item_schema = schema.get("items")
        if item_schema is not None:
            for index, element in enumerate(instance):
                errors.extend(validate(element, item_schema, f"{path}[{index}]"))

    if isinstance(instance, dict):
        required = schema.get("required", [])
        for key in required:
            if key not in instance:
                errors.append(f"{path}.{key}: required property is missing")

        properties = schema.get("properties", {})
        for key, sub_schema in properties.items():
            if key in instance:
                errors.extend(validate(instance[key], sub_schema, f"{path}.{key}"))

        if schema.get("additionalProperties") is False:
            allowed = set(properties.keys())
            for key in instance.keys():
                if key not in allowed:
                    errors.append(f"{path}.{key}: additional property not allowed")

    return errors


def list_candidates(out: list[str]) -> int:
    if not CANDIDATES_DIR.exists():
        out.append(json.dumps({"ok": True, "candidates": []}, ensure_ascii=False))
        return 0
    rows = []
    for child in sorted(CANDIDATES_DIR.iterdir()):
        if not child.is_dir():
            continue
        profile_path = child / "profile.json"
        if not profile_path.exists():
            rows.append({"slug": child.name, "profile_present": False})
            continue
        try:
            profile = load_json(profile_path)
            rows.append({
                "slug": child.name,
                "profile_present": True,
                "full_name": profile.get("personal", {}).get("full_name"),
                "email": profile.get("personal", {}).get("email"),
            })
        except json.JSONDecodeError as exc:
            rows.append({
                "slug": child.name,
                "profile_present": True,
                "error": f"invalid JSON: {exc}",
            })
    out.append(json.dumps({"ok": True, "candidates": rows}, ensure_ascii=False, indent=2))
    return 0


def show_candidate(slug: str, out: list[str]) -> int:
    directory = CANDIDATES_DIR / slug
    if not directory.is_dir():
        out.append(json.dumps({"ok": False, "error": f"unknown slug: {slug}"}, ensure_ascii=False))
        return 1
    profile_path = directory / "profile.json"
    if not profile_path.exists():
        out.append(json.dumps({
            "ok": False,
            "error": f"profile.json not found at {profile_path}",
        }, ensure_ascii=False))
        return 2
    profile = load_json(profile_path)
    personal = profile.get("personal", {})
    summary = {
        "slug": profile.get("slug"),
        "full_name": personal.get("full_name"),
        "email": personal.get("email"),
        "phone": personal.get("phone"),
        "location": personal.get("location"),
        "headline_pt": profile.get("headline", {}).get("pt"),
        "experience_count": len(profile.get("experience", [])),
        "education_count": len(profile.get("education", [])),
        "skills_group_count": len(profile.get("skills", {}).get("groups", [])),
        "languages_count": len(profile.get("languages", [])),
    }
    preferences_path = directory / "preferences.json"
    if preferences_path.exists():
        preferences = load_json(preferences_path)
        summary["operation_mode"] = preferences.get("operation_mode")
        summary["target_roles"] = preferences.get("target_roles")
    out.append(json.dumps({"ok": True, "summary": summary}, ensure_ascii=False, indent=2))
    return 0


def validate_candidate(slug: str, out: list[str]) -> int:
    directory = CANDIDATES_DIR / slug
    if not directory.is_dir():
        out.append(json.dumps({"ok": False, "error": f"unknown slug: {slug}"}, ensure_ascii=False))
        return 1
    report: dict[str, Any] = {"ok": True, "slug": slug, "files": {}}
    for filename, schema_name in FILES_AND_SCHEMAS.items():
        path = directory / filename
        if not path.exists():
            report["ok"] = False
            report["files"][filename] = {"ok": False, "error": "file not found"}
            continue
        try:
            instance = load_json(path)
        except json.JSONDecodeError as exc:
            report["ok"] = False
            report["files"][filename] = {"ok": False, "error": f"invalid JSON: {exc}"}
            continue
        schema = load_schema(schema_name)
        errors = validate(instance, schema)
        if errors:
            report["ok"] = False
            report["files"][filename] = {"ok": False, "errors": errors}
        else:
            report["files"][filename] = {"ok": True}
    out.append(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 2


def create_candidate(slug: str, out: list[str]) -> int:
    if not re.fullmatch(r"[a-z][a-z0-9-]*[a-z0-9]", slug):
        out.append(json.dumps({
            "ok": False,
            "error": "slug must be kebab-case, lowercase, start with a letter",
        }, ensure_ascii=False))
        return 1
    directory = CANDIDATES_DIR / slug
    if directory.exists():
        out.append(json.dumps({
            "ok": False,
            "error": f"candidate already exists at {directory}",
        }, ensure_ascii=False))
        return 1
    directory.mkdir(parents=True)
    (directory / "resume").mkdir()

    skeleton_profile = {
        "slug": slug,
        "personal": {
            "full_name": "",
            "email": "",
            "phone": "",
            "location": {"city": "", "country": ""},
        },
        "headline": {"pt": "", "en": ""},
        "summary": {"pt": "", "en": ""},
        "links": {},
        "experience": [],
        "education": [],
        "skills": {"groups": []},
        "languages": [],
    }
    skeleton_preferences = {
        "target_roles": [],
        "seniority": ["mid"],
        "work_modes": ["remote"],
        "employment_types": ["clt"],
        "allowed_locations": [{"city": "", "country": "BR"}],
        "platforms": ["linkedin"],
        "minimum_match_score": 70,
        "daily_application_limit": 5,
        "operation_mode": "discovery",
    }
    skeleton_answers = {
        "answers": [],
        "defaults": {"action": "flag_for_review", "escalation_channel": "log_only"},
    }
    (directory / "profile.json").write_text(
        json.dumps(skeleton_profile, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (directory / "preferences.json").write_text(
        json.dumps(skeleton_preferences, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (directory / "screening-answers.json").write_text(
        json.dumps(skeleton_answers, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    out.append(json.dumps({
        "ok": True,
        "created_at": str(directory),
        "next_step": "Edit the three JSON files, add profile.png to resume/, then run validate.",
    }, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Candidate management CLI.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List known candidates.")  # noqa: F841

    p_show = sub.add_parser("show", help="Show a summary of one candidate.")
    p_show.add_argument("--slug", required=True)

    p_validate = sub.add_parser("validate", help="Validate candidate JSON files against the schemas.")
    p_validate.add_argument("--slug", required=True)

    p_create = sub.add_parser("create", help="Create a skeleton for a new candidate.")
    p_create.add_argument("--slug", required=True)

    args = parser.parse_args(argv)
    out: list[str] = []
    if args.command == "list":
        rc = list_candidates(out)
    elif args.command == "show":
        rc = show_candidate(args.slug, out)
    elif args.command == "validate":
        rc = validate_candidate(args.slug, out)
    elif args.command == "create":
        rc = create_candidate(args.slug, out)
    else:
        parser.error(f"unknown command: {args.command}")
        return 1
    print("\n".join(out))
    return rc


if __name__ == "__main__":
    sys.exit(main())
