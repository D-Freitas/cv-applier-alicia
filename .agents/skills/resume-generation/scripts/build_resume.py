#!/usr/bin/env python3
"""Resume builder.

Reads a candidate profile from candidates/<slug>/profile.json, renders a
LaTeX source file by substituting <<<PLACEHOLDER>>> tokens in the chosen
template, compiles the PDF with tectonic, and validates the output by
extracting text with pdftotext and looking for key fields.

Exit codes:
    0  success (PDF compiled and validated)
    1  usage error
    2  data or toolchain error
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[4]
TEMPLATES_DIR = PROJECT_ROOT / "templates"
PARTIALS_DIR = TEMPLATES_DIR / "partials"
I18N_DIR = TEMPLATES_DIR / "i18n"
CANDIDATES_DIR = PROJECT_ROOT / "candidates"
DATA_DIR = PROJECT_ROOT / "data"

SUPPORTED_TEMPLATES = ["ats", "professional"]
SUPPORTED_LANGS = ["pt", "en"]


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def tex_escape(value: str) -> str:
    """Escape characters that have special meaning in LaTeX."""
    if value is None:
        return ""
    value = str(value)
    value = value.replace("\\", r"\textbackslash{}")
    value = value.replace("&", r"\&")
    value = value.replace("%", r"\%")
    value = value.replace("$", r"\$")
    value = value.replace("#", r"\#")
    value = value.replace("_", r"\_")
    value = value.replace("{", r"\{")
    value = value.replace("}", r"\}")
    value = value.replace("~", r"\textasciitilde{}")
    value = value.replace("^", r"\textasciicircum{}")
    return value


def format_period(start: str, end: str | None, i18n: dict) -> str:
    """Format a date range for the current locale (e.g., 'Nov/2023 -- Present')."""
    months = i18n["months"]
    start_year, start_month = start.split("-")
    start_fmt = f"{months[start_month]}/{start_year}"
    if end is None:
        return start_fmt
    if end == "present":
        return f"{start_fmt} -- {i18n['present']}"
    end_year, end_month = end.split("-")
    end_fmt = f"{months[end_month]}/{end_year}"
    return f"{start_fmt} -- {end_fmt}"


def pick(data: dict, lang: str, key: str = "") -> str:
    """Pick the localized value from a {pt, en} object."""
    if key:
        data = data.get(key, {})
    if not isinstance(data, dict):
        return str(data)
    return str(data.get(lang, ""))


def render_contact_block(profile: dict, i18n: dict) -> str:
    """Render the sidebar contact block for the professional template."""
    personal = profile["personal"]
    links = profile.get("links", {})
    location = personal["location"]
    lines = []

    city_state = location["city"]
    if location.get("state"):
        city_state = f"{city_state}, {location['state']}"
    lines.append(tex_escape(city_state) + r"\par")

    if location.get("postal_code"):
        lines.append("CEP " + tex_escape(location["postal_code"]) + r"\par")

    country_map = {"BR": "Brasil", "US": "Estados Unidos", "PT": "Portugal"}
    country_label = country_map.get(location["country"], location["country"])
    lines.append(tex_escape(country_label) + r"\par")

    lines.append(tex_escape(personal["phone"]) + r"\par")

    email = personal["email"]
    lines.append(
        rf"\href{{mailto:{email}}}{{{tex_escape(email)}}}\par"
    )

    if links.get("linkedin"):
        url = links["linkedin"]
        label = url.replace("https://www.", "").replace("https://", "").rstrip("/")
        lines.append(rf"\href{{{url}}}{{{tex_escape(label)}}}\par")

    if links.get("github"):
        url = links["github"]
        label = url.replace("https://www.", "").replace("https://", "").rstrip("/")
        lines.append(rf"\href{{{url}}}{{{tex_escape(label)}}}")

    return "\n".join(lines)


def render_contact_line_ats(profile: dict) -> str:
    """Render a single-line contact row for the ATS template."""
    personal = profile["personal"]
    links = profile.get("links", {})
    parts = []
    location = personal["location"]
    city_state = location["city"]
    if location.get("state"):
        city_state = f"{city_state}, {location['state']}"
    parts.append(tex_escape(city_state))
    parts.append(tex_escape(personal["phone"]))
    email = personal["email"]
    parts.append(rf"\href{{mailto:{email}}}{{{tex_escape(email)}}}")
    for key in ("linkedin", "github", "portfolio", "website"):
        if links.get(key):
            url = links[key]
            label = url.replace("https://www.", "").replace("https://", "").rstrip("/")
            parts.append(rf"\href{{{url}}}{{{tex_escape(label)}}}")
    return r" \textbar{} ".join(parts)


def render_experience(experience: list[dict], lang: str, i18n: dict, partial: str) -> str:
    """Render every experience block using the _job.tex partial."""
    blocks = []
    for item in experience:
        title = tex_escape(pick(item["title"], lang))
        company = tex_escape(item["company"])
        location = tex_escape(item.get("location", ""))
        period = tex_escape(format_period(item["start_date"], item.get("end_date"), i18n))
        bullet_lines = [
            f"    \\item {tex_escape(bullet)}"
            for bullet in item["bullets"][lang]
        ]
        bullets = "\n".join(bullet_lines)
        block = (
            partial
            .replace("<<<TITLE>>>", title)
            .replace("<<<COMPANY>>>", company)
            .replace("<<<LOCATION>>>", location)
            .replace("<<<PERIOD>>>", period)
            .replace("<<<BULLETS>>>", bullets)
        )
        blocks.append(block)
    return "\n".join(blocks)


def render_education(education: list[dict], lang: str, i18n: dict, partial: str) -> str:
    """Render every education block using the _education.tex partial."""
    blocks = []
    for item in education:
        degree = tex_escape(pick(item["degree"], lang))
        institution = tex_escape(item["institution"])
        period = tex_escape(format_period(item["start_date"], item.get("end_date"), i18n))
        block = (
            partial
            .replace("<<<DEGREE>>>", degree)
            .replace("<<<INSTITUTION>>>", institution)
            .replace("<<<PERIOD>>>", period)
        )
        blocks.append(block)
    return "\n".join(blocks)


def render_skills_sidebar(groups: list[dict], lang: str, partial: str) -> str:
    """Render skill groups for the professional template (sidebar list)."""
    blocks = []
    for group in groups:
        name = tex_escape(pick(group["name"], lang))
        items = "\n".join(
            rf"\skill{{{tex_escape(item)}}}" for item in group["items"]
        )
        block = partial.replace("<<<NAME>>>", name).replace("<<<ITEMS>>>", items)
        blocks.append(block)
    return "\n".join(blocks)


def render_skills_inline(groups: list[dict], lang: str, partial: str) -> str:
    """Render skill groups for the ATS template (one line per group)."""
    blocks = []
    for group in groups:
        name = tex_escape(pick(group["name"], lang))
        items = ", ".join(tex_escape(item) for item in group["items"])
        block = partial.replace("<<<NAME>>>", name).replace("<<<ITEMS>>>", items)
        blocks.append(block)
    return "\n".join(blocks)


def render_languages(languages: list[dict], lang: str) -> str:
    """Render the languages block."""
    lines = []
    for item in languages:
        name = tex_escape(pick(item["name"], lang))
        level = tex_escape(pick(item["level"], lang))
        lines.append(rf"{name}\, \textcolor{{muted}}{{---\, {level}}}\par\vspace{{0.05em}}")
    return "\n".join(lines)


def render_languages_ats(languages: list[dict], lang: str) -> str:
    """Render the languages block for the ATS template (inline)."""
    parts = []
    for item in languages:
        name = tex_escape(pick(item["name"], lang))
        level = tex_escape(pick(item["level"], lang))
        parts.append(f"{name} ({level})")
    return r" \textbar{} ".join(parts)


def build_tex(profile: dict, template: str, lang: str) -> str:
    """Render the final LaTeX source as a single string."""
    i18n = load_json(I18N_DIR / f"{lang}.json")
    template_text = (TEMPLATES_DIR / f"{template}.tex").read_text(encoding="utf-8")
    partial_job = (PARTIALS_DIR / "_job.tex").read_text(encoding="utf-8")
    partial_edu = (PARTIALS_DIR / "_education.tex").read_text(encoding="utf-8")
    partial_skill = (PARTIALS_DIR / "_skill_group.tex").read_text(encoding="utf-8")

    experience_blocks = render_experience(profile["experience"], lang, i18n, partial_job)
    education_blocks = render_education(profile["education"], lang, i18n, partial_edu)

    if template == "professional":
        skill_blocks = render_skills_sidebar(
            profile["skills"]["groups"], lang, partial_skill
        )
        languages_block = render_languages(profile["languages"], lang)
    else:
        skill_blocks = render_skills_inline(
            profile["skills"]["groups"], lang, partial_skill
        )
        languages_block = render_languages_ats(profile["languages"], lang)

    personal = profile["personal"]
    location = personal["location"]
    location_short = location["city"]
    if location.get("state"):
        location_short = f"{location_short}, {location['state']}"

    replacements = {
        "<<<NAME>>>": tex_escape(personal["full_name"]),
        "<<<HEADLINE>>>": tex_escape(pick(profile["headline"], lang)),
        "<<<LOCATION_SHORT>>>": tex_escape(location_short),
        "<<<PHONE>>>": tex_escape(personal["phone"]),
        "<<<EMAIL>>>": personal["email"],
        "<<<SUMMARY>>>": tex_escape(pick(profile["summary"], lang)),
        "<<<LABEL_SUMMARY>>>": tex_escape(i18n["summary"]),
        "<<<LABEL_EXPERIENCE>>>": tex_escape(i18n["experience"]),
        "<<<LABEL_EDUCATION>>>": tex_escape(i18n["education"]),
        "<<<LABEL_SKILLS>>>": tex_escape(i18n["skills"]),
        "<<<LABEL_CONTACT>>>": tex_escape(i18n["contact"]),
        "<<<LABEL_LANGUAGES>>>": tex_escape(i18n["languages"]),
        "<<<EXPERIENCE_BLOCKS>>>": experience_blocks,
        "<<<EDUCATION_BLOCKS>>>": education_blocks,
        "<<<SKILL_BLOCKS>>>": skill_blocks,
        "<<<LANGUAGES_BLOCK>>>": languages_block,
        "<<<PHOTO_FILENAME>>>": profile.get("photo", {}).get("filename", "profile.png"),
    }

    if template == "professional":
        replacements["<<<CONTACT_BLOCK>>>"] = render_contact_block(profile, i18n)
    else:
        replacements["<<<CONTACT_LINE>>>"] = render_contact_line_ats(profile)

    rendered = template_text
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)
    return rendered


def compile_pdf(tex_path: Path) -> subprocess.CompletedProcess:
    """Run tectonic to compile the .tex into a PDF in the same directory."""
    return subprocess.run(
        ["tectonic", "-X", "compile", "-k", tex_path.name],
        cwd=tex_path.parent,
        capture_output=True,
        text=True,
    )


def extract_text(pdf_path: Path) -> str:
    """Extract all textual content from the PDF using pdftotext."""
    result = subprocess.run(
        ["pdftotext", "-layout", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def validate_text(profile: dict, lang: str, extracted: str) -> dict:
    """Return a report with the expected keywords and which ones were found."""
    personal = profile["personal"]
    expected: list[str] = [
        personal["full_name"],
        personal["email"],
        personal["phone"].split()[-1],
    ]
    for experience in profile["experience"]:
        expected.append(experience["company"])
        title = pick(experience["title"], lang)
        if title:
            expected.append(title.split()[0])
    for item in profile["education"]:
        expected.append(item["institution"])

    normalized = extracted.lower()
    present = []
    missing = []
    for keyword in expected:
        if keyword.lower() in normalized:
            present.append(keyword)
        else:
            missing.append(keyword)

    coverage = len(present) / len(expected) if expected else 0.0
    return {
        "expected_count": len(expected),
        "present_count": len(present),
        "missing_count": len(missing),
        "coverage": round(coverage, 3),
        "missing": missing,
        "ok": not missing,
    }


def build_one(slug: str, template: str, lang: str) -> dict:
    if template not in SUPPORTED_TEMPLATES:
        return {"ok": False, "error": f"unknown template: {template}"}
    if lang not in SUPPORTED_LANGS:
        return {"ok": False, "error": f"unknown lang: {lang}"}

    candidate_dir = CANDIDATES_DIR / slug
    profile_path = candidate_dir / "profile.json"
    if not profile_path.exists():
        return {"ok": False, "error": f"profile.json not found at {profile_path}"}
    profile = load_json(profile_path)

    output_dir = DATA_DIR / slug
    output_dir.mkdir(parents=True, exist_ok=True)

    photo_source = candidate_dir / "resume" / profile.get("photo", {}).get("filename", "profile.png")
    if photo_source.exists():
        shutil.copy2(photo_source, output_dir / photo_source.name)

    tex_source = build_tex(profile, template, lang)
    tex_path = output_dir / f"{template}_{lang}.tex"
    tex_path.write_text(tex_source, encoding="utf-8")

    compile_result = compile_pdf(tex_path)
    pdf_path = tex_path.with_suffix(".pdf")

    if compile_result.returncode != 0 or not pdf_path.exists():
        return {
            "ok": False,
            "stage": "compile",
            "tex_path": str(tex_path),
            "tectonic_stdout": compile_result.stdout[-2000:],
            "tectonic_stderr": compile_result.stderr[-2000:],
        }

    extracted = extract_text(pdf_path)
    validation = validate_text(profile, lang, extracted)

    validation_path = tex_path.with_suffix(".validation.json")
    validation_path.write_text(
        json.dumps({
            "slug": slug,
            "template": template,
            "lang": lang,
            "pdf": str(pdf_path),
            "text_length": len(extracted),
            "validation": validation,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "ok": validation["ok"],
        "stage": "validate" if not validation["ok"] else "success",
        "tex_path": str(tex_path),
        "pdf_path": str(pdf_path),
        "validation": validation,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a LaTeX resume and compile to PDF.")
    parser.add_argument("--slug", required=True, help="Candidate slug (directory under candidates/)")
    parser.add_argument("--template", default="professional", choices=SUPPORTED_TEMPLATES)
    parser.add_argument("--lang", default="pt", choices=SUPPORTED_LANGS)
    parser.add_argument("--all", action="store_true", help="Build all 4 default combinations")
    args = parser.parse_args(argv)

    if args.all:
        results = []
        rc = 0
        for template in SUPPORTED_TEMPLATES:
            for lang in SUPPORTED_LANGS:
                result = build_one(args.slug, template, lang)
                results.append({"template": template, "lang": lang, **result})
                if not result.get("ok"):
                    rc = 2
        print(json.dumps({"ok": rc == 0, "results": results}, ensure_ascii=False, indent=2))
        return rc

    result = build_one(args.slug, args.template, args.lang)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    sys.exit(main())
