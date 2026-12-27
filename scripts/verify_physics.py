#!/usr/bin/env python3
"""Mandatory automated QA gate for Phys 103 Second.

Scans all JSON files under src/data/ and fails with exit code 1 if ANY
data integrity, LaTeX, physics verification, image, duplication, cap,
or explanation quality rule is violated.

Usage:
    python scripts/verify_physics.py
    python scripts/verify_physics.py --self-test
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

MAX_TOTAL_QUESTIONS = 450
MIN_EXPLANATION_LEN = 80
MIN_WHY_WRONG_LEN = 10

VISUAL_TRIGGER_RE = re.compile(
    r"\b(shown|figure|fig\.?|diagram|graph|below(?!\s+the\s+(?:surface|horizontal|water|sea|ground|rod|x-axis|floor|level|top|roof|ceiling|pivot))|u[-\s]?tube|seesaw|pivoted\s+rod)\b",
    re.IGNORECASE,
)

CID_RE = re.compile(r"\(cid:\d+\)")

# Explicit corrupted PDF font characters / mojibake markers
BAD_CHARS = {
    "\u00f0": "ð (garbled PDF font char)",
    "\u00d0": "Ð (garbled PDF font char)",
    "\u00fe": "þ (garbled PDF font char)",
    "\u00de": "Þ (garbled PDF font char)",
    "\ufffd": "replacement character U+FFFD",
}

MOJIBAKE_RE = re.compile(
    r"(?:"
    r"Ã[\x80-\xbf]"
    r"|Â[\x80-\xbf]"
    r"|â€[\x80-\xbf\u2018-\u2026\u20ac\u2122\u0153\u0161\u017e\u0178]?"
    r"|ï¬[\x80-\x86]?"
    r")"
)


def is_pua(ch: str) -> bool:
    cp = ord(ch)
    return (
        (0xE000 <= cp <= 0xF8FF)
        or (0xF0000 <= cp <= 0xFFFFD)
        or (0x100000 <= cp <= 0x10FFFD)
    )


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


def check_mojibake(value: str, location: str, errors: list[str]) -> None:
    for bad_ch, desc in BAD_CHARS.items():
        if bad_ch in value:
            errors.append(f"{location}: contains corrupted character {desc}")
            break

    for ch in value:
        if is_pua(ch):
            errors.append(
                f"{location}: contains Private Use Area character U+{ord(ch):04X}"
            )
            break
        cp = ord(ch)
        if cp < 32 and ch not in ("\n", "\r", "\t"):
            errors.append(f"{location}: contains illegal control character U+{cp:04X}")
            break

    if CID_RE.search(value):
        errors.append(f"{location}: contains raw PDF glyph token '(cid:...)'")

    match = MOJIBAKE_RE.search(value)
    if match:
        errors.append(
            f"{location}: contains likely mojibake sequence {match.group(0)!r}"
        )


def check_latex_delimiters(value: str, location: str, errors: list[str]) -> None:
    """Validate balanced $...$ and $$...$$ delimiters respecting escaped \\$."""
    n = len(value)
    i = 0
    mode: str | None = None  # None, "inline", or "display"
    open_pos = -1
    content_start = -1

    while i < n:
        ch = value[i]
        if ch == "\\":
            i += 2
            continue

        if ch == "$":
            is_double = i + 1 < n and value[i + 1] == "$"
            if mode is None:
                if is_double:
                    mode = "display"
                    open_pos = i
                    content_start = i + 2
                    i += 2
                else:
                    mode = "inline"
                    open_pos = i
                    content_start = i + 1
                    i += 1
            elif mode == "display":
                if is_double:
                    inner = value[content_start:i].strip()
                    if not inner:
                        errors.append(
                            f"{location}: empty display LaTeX block '$$ $$' at index {open_pos}"
                        )
                    mode = None
                    i += 2
                else:
                    errors.append(
                        f"{location}: stray '$' inside display math '$$' opened at index {open_pos}"
                    )
                    i += 1
            elif mode == "inline":
                if is_double:
                    errors.append(
                        f"{location}: mismatched '$$' closing inline math '$' opened at index {open_pos}"
                    )
                    i += 2
                else:
                    inner = value[content_start:i].strip()
                    if not inner:
                        errors.append(
                            f"{location}: empty inline LaTeX expression '$ $' at index {open_pos}"
                        )
                    mode = None
                    i += 1
            continue

        i += 1

    if mode == "inline":
        errors.append(
            f"{location}: unbalanced inline LaTeX '$' opened at index {open_pos}"
        )
    elif mode == "display":
        errors.append(
            f"{location}: unbalanced display LaTeX '$$' opened at index {open_pos}"
        )


def validate_image_path(
    image_path: Any, public_dir: Path, location: str, errors: list[str]
) -> bool:
    if not isinstance(image_path, str) or not image_path.strip():
        errors.append(f"{location}: imagePath must be a non-empty string")
        return False

    path_str = image_path.strip()
    if path_str.startswith("/"):
        errors.append(
            f"{location}: imagePath '{path_str}' uses absolute '/' path (must start with './assets/images/')"
        )
        return False

    if not path_str.startswith("./assets/images/"):
        errors.append(
            f"{location}: imagePath '{path_str}' must start with './assets/images/'"
        )
        return False

    if ".." in path_str.split("/"):
        errors.append(f"{location}: imagePath '{path_str}' must not contain '..'")
        return False

    rel = path_str[2:]  # strip leading "./"
    full_path = public_dir / Path(rel)
    if not full_path.exists() or not full_path.is_file():
        errors.append(
            f"{location}: imagePath '{path_str}' does not exist at '{full_path}'"
        )
        return False

    if full_path.stat().st_size == 0:
        errors.append(
            f"{location}: imagePath '{path_str}' points to an empty (0-byte) file"
        )
        return False

    return True


def validate_svg_diagram(svg: Any, location: str, errors: list[str]) -> bool:
    if not isinstance(svg, str) or not svg.strip():
        errors.append(f"{location}: svgDiagram must be a non-empty SVG string")
        return False

    stripped = svg.strip()
    if "<svg" not in stripped.lower():
        errors.append(f"{location}: svgDiagram does not contain an '<svg' element")
        return False

    try:
        root = ET.fromstring(stripped)
    except ET.ParseError as exc:
        errors.append(f"{location}: svgDiagram is invalid XML ({exc})")
        return False

    tag_local = root.tag.split("}")[-1].lower()
    if tag_local != "svg":
        errors.append(f"{location}: svgDiagram root element must be <svg>, got <{tag_local}>")
        return False

    return True


def scan_strings_recursive(
    node: Any,
    location: str,
    public_dir: Path,
    errors: list[str],
    checked_image_locations: set[str],
    checked_svg_locations: set[str],
) -> None:
    if isinstance(node, str):
        check_mojibake(node, location, errors)
        check_latex_delimiters(node, location, errors)
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            scan_strings_recursive(
                item,
                f"{location}[{idx}]",
                public_dir,
                errors,
                checked_image_locations,
                checked_svg_locations,
            )
    elif isinstance(node, dict):
        for key, value in node.items():
            child_loc = f"{location}.{key}"
            if key == "imagePath" and value is not None:
                if child_loc not in checked_image_locations:
                    checked_image_locations.add(child_loc)
                    validate_image_path(value, public_dir, child_loc, errors)
            elif key == "svgDiagram" and value is not None:
                if child_loc not in checked_svg_locations:
                    checked_svg_locations.add(child_loc)
                    validate_svg_diagram(value, child_loc, errors)
            scan_strings_recursive(
                value,
                child_loc,
                public_dir,
                errors,
                checked_image_locations,
                checked_svg_locations,
            )


def extract_questions(
    data: Any, rel_path: str, bucket: str, errors: list[str]
) -> list[tuple[str, dict[str, Any]]]:
    """Return list of (location, question_dict) entries extracted from a JSON file."""
    extracted: list[tuple[str, dict[str, Any]]] = []

    if bucket in ("questions", "exams"):
        if isinstance(data, list):
            for i, item in enumerate(data):
                if isinstance(item, dict):
                    extracted.append((f"{rel_path}[{i}]", item))
                else:
                    errors.append(f"{rel_path}[{i}]: expected question object")
        elif isinstance(data, dict) and isinstance(data.get("questions"), list):
            for i, item in enumerate(data["questions"]):
                if isinstance(item, dict):
                    extracted.append((f"{rel_path}.questions[{i}]", item))
                else:
                    errors.append(f"{rel_path}.questions[{i}]: expected question object")
        else:
            errors.append(
                f"{rel_path}: expected a JSON array or an object with a 'questions' array"
            )
    elif bucket == "lessons":
        if isinstance(data, dict) and "checkQuestions" in data:
            cq = data["checkQuestions"]
            if not isinstance(cq, list):
                errors.append(f"{rel_path}.checkQuestions: expected an array")
            else:
                for i, item in enumerate(cq):
                    if isinstance(item, dict):
                        extracted.append((f"{rel_path}.checkQuestions[{i}]", item))
                    else:
                        errors.append(
                            f"{rel_path}.checkQuestions[{i}]: expected question object"
                        )

    return extracted


def validate_question(
    q: dict[str, Any],
    base_loc: str,
    bucket: str,
    public_dir: Path,
    errors: list[str],
    checked_image_locations: set[str],
    checked_svg_locations: set[str],
) -> tuple[str | None, str | None]:
    qid_raw = q.get("id")
    qid = qid_raw.strip() if isinstance(qid_raw, str) else None
    loc = f"{base_loc} ({qid})" if qid else base_loc

    if not qid:
        errors.append(f"{loc}: missing or empty string 'id'")

    stem_raw = q.get("stem")
    stem = stem_raw.strip() if isinstance(stem_raw, str) else ""
    if not stem:
        errors.append(f"{loc}: missing or empty string 'stem'")

    # Options & correctIndex
    options = q.get("options")
    correct_index = q.get("correctIndex")
    valid_options_count = 0

    if not isinstance(options, list) or len(options) < 2:
        errors.append(f"{loc}: 'options' must be a list with at least 2 items")
    else:
        valid_options_count = len(options)
        seen_opts: dict[str, int] = {}
        for idx, opt in enumerate(options):
            if not isinstance(opt, str) or not opt.strip():
                errors.append(f"{loc}: option[{idx}] is empty or not a string")
                continue
            norm_opt = normalize_text(opt)
            if norm_opt in seen_opts:
                errors.append(
                    f"{loc}: duplicate option text at index {idx} (matches index {seen_opts[norm_opt]})"
                )
            else:
                seen_opts[norm_opt] = idx

    correct_idx_valid = (
        isinstance(correct_index, int)
        and not isinstance(correct_index, bool)
        and 0 <= correct_index < valid_options_count
    )
    if not correct_idx_valid:
        errors.append(
            f"{loc}: invalid 'correctIndex' ({correct_index!r}) for {valid_options_count} options"
        )

    # isNumerical (Phase 1-4B) OR type ("calculation" | "theory") (Phase 5A+)
    is_numerical = q.get("isNumerical")
    q_type = q.get("type")
    if isinstance(is_numerical, bool):
        needs_python = is_numerical
    elif q_type in ("calculation", "theory"):
        needs_python = q_type == "calculation"
    else:
        errors.append(
            f"{loc}: must specify boolean 'isNumerical' or 'type' ('calculation'|'theory')"
        )
        needs_python = False

    if needs_python and q.get("verifiedByPython") is not True:
        errors.append(
            f"{loc}: numerical question is missing 'verifiedByPython': true"
        )

    # Visual check (imagePath / svgDiagram)
    has_valid_image = False
    has_valid_svg = False

    if q.get("imagePath") is not None:
        img_loc = f"{base_loc}.imagePath"
        checked_image_locations.add(img_loc)
        has_valid_image = validate_image_path(
            q.get("imagePath"), public_dir, loc, errors
        )

    if q.get("svgDiagram") is not None:
        svg_loc = f"{base_loc}.svgDiagram"
        checked_svg_locations.add(svg_loc)
        has_valid_svg = validate_svg_diagram(
            q.get("svgDiagram"), loc, errors
        )

    if stem:
        match = VISUAL_TRIGGER_RE.search(stem)
        if match and not (has_valid_image or has_valid_svg):
            errors.append(
                f"{loc}: stem contains visual trigger word '{match.group(0)}' "
                f"without a valid 'imagePath' in public/ or inline 'svgDiagram'"
            )

    # Explanation quality (supports explanationAr or explanation)
    explanation = q.get("explanationAr") if "explanationAr" in q else q.get("explanation")
    if not isinstance(explanation, str) or len(explanation.strip()) < MIN_EXPLANATION_LEN:
        actual_len = len(explanation.strip()) if isinstance(explanation, str) else 0
        errors.append(
            f"{loc}: 'explanationAr'/'explanation' too short or missing ({actual_len} chars; min {MIN_EXPLANATION_LEN})"
        )

    # whyWrong breakdown (supports dict keyed by wrong option indices OR array of length len(options))
    why_wrong = q.get("whyWrong")
    if isinstance(why_wrong, dict):
        if correct_idx_valid and valid_options_count >= 2:
            expected_keys = {
                str(i) for i in range(valid_options_count) if i != correct_index
            }
            actual_keys = set(str(k) for k in why_wrong.keys())

            missing = sorted(expected_keys - actual_keys)
            if missing:
                errors.append(
                    f"{loc}: 'whyWrong' missing breakdown for option index/indices: {', '.join(missing)}"
                )

            extra = sorted(actual_keys - expected_keys)
            if extra:
                errors.append(
                    f"{loc}: 'whyWrong' contains invalid or correct-option index/indices: {', '.join(extra)}"
                )

            for key in sorted(expected_keys & actual_keys):
                val = why_wrong.get(key)
                if not isinstance(val, str) or len(val.strip()) < MIN_WHY_WRONG_LEN:
                    actual_len = len(val.strip()) if isinstance(val, str) else 0
                    errors.append(
                        f"{loc}: 'whyWrong[{key}]' too short or empty ({actual_len} chars; min {MIN_WHY_WRONG_LEN})"
                    )
    elif isinstance(why_wrong, list):
        if correct_idx_valid and valid_options_count >= 2:
            if len(why_wrong) != valid_options_count:
                errors.append(
                    f"{loc}: 'whyWrong' array length ({len(why_wrong)}) must match options length ({valid_options_count})"
                )
            else:
                for i, val in enumerate(why_wrong):
                    if i == correct_index:
                        continue
                    if not isinstance(val, str) or len(val.strip()) < MIN_WHY_WRONG_LEN:
                        actual_len = len(val.strip()) if isinstance(val, str) else 0
                        errors.append(
                            f"{loc}: 'whyWrong[{i}]' too short or empty ({actual_len} chars; min {MIN_WHY_WRONG_LEN})"
                        )
    else:
        errors.append(f"{loc}: missing or invalid 'whyWrong' object/array")

    return qid, normalize_text(stem) if stem else None


def verify_repository(data_dir: Path, public_dir: Path) -> tuple[bool, list[str], dict[str, int]]:
    errors: list[str] = []
    stats = {
        "json_files": 0,
        "bank_questions": 0,
        "exam_questions": 0,
        "lesson_check_questions": 0,
        "total_questions": 0,
    }

    if not data_dir.exists():
        errors.append(f"Data directory does not exist: {data_dir}")
        return False, errors, stats

    json_files = sorted(data_dir.rglob("*.json"))
    stats["json_files"] = len(json_files)

    seen_ids: dict[str, tuple[str, str]] = {}  # id -> (bucket, loc)
    seen_stems: dict[str, tuple[str, str]] = {}  # norm_stem -> (bucket, loc)
    bank_ids: set[str] = set()
    exam_ids: set[str] = set()
    bank_stems: set[str] = set()
    exam_stems: set[str] = set()

    for json_path in json_files:
        rel_path = json_path.relative_to(data_dir).as_posix()
        try:
            raw_text = json_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{rel_path}: invalid UTF-8 encoding ({exc})")
            continue

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            errors.append(f"{rel_path}: invalid JSON ({exc})")
            continue

        top_dir = rel_path.split("/", 1)[0]
        bucket = top_dir if top_dir in ("questions", "exams", "lessons") else "other"

        checked_image_locations: set[str] = set()
        checked_svg_locations: set[str] = set()

        extracted = extract_questions(data, rel_path, bucket, errors)
        for base_loc, q in extracted:
            qid, norm_stem = validate_question(
                q,
                base_loc,
                bucket,
                public_dir,
                errors,
                checked_image_locations,
                checked_svg_locations,
            )
            stats["total_questions"] += 1
            if bucket == "questions":
                stats["bank_questions"] += 1
            elif bucket == "exams":
                stats["exam_questions"] += 1
            elif bucket == "lessons":
                stats["lesson_check_questions"] += 1

            loc = f"{base_loc} ({qid})" if qid else base_loc

            if qid:
                if qid in seen_ids:
                    prev_bucket, prev_loc = seen_ids[qid]
                    errors.append(
                        f"{loc}: duplicate question id '{qid}' (already seen at {prev_loc})"
                    )
                else:
                    seen_ids[qid] = (bucket, loc)

                if bucket == "questions":
                    bank_ids.add(qid)
                elif bucket == "exams":
                    exam_ids.add(qid)

            if norm_stem:
                if norm_stem in seen_stems:
                    prev_bucket, prev_loc = seen_stems[norm_stem]
                    errors.append(
                        f"{loc}: duplicate question stem (already seen at {prev_loc})"
                    )
                else:
                    seen_stems[norm_stem] = (bucket, loc)

                if bucket == "questions":
                    bank_stems.add(norm_stem)
                elif bucket == "exams":
                    exam_stems.add(norm_stem)

        # Deep recursive scan of all strings, imagePath, and svgDiagram
        scan_strings_recursive(
            data,
            rel_path,
            public_dir,
            errors,
            checked_image_locations,
            checked_svg_locations,
        )

    # Explicit bank/exam overlap summary check
    id_overlap = sorted(bank_ids & exam_ids)
    if id_overlap:
        errors.append(
            f"Bank/Exam ID overlap detected ({len(id_overlap)}): {', '.join(id_overlap[:10])}"
        )

    stem_overlap_count = len(bank_stems & exam_stems)
    if stem_overlap_count > 0:
        errors.append(
            f"Bank/Exam stem overlap detected ({stem_overlap_count} duplicate stem(s) between questions/ and exams/)"
        )

    # Hard cap
    if stats["total_questions"] > MAX_TOTAL_QUESTIONS:
        errors.append(
            f"Total question count {stats['total_questions']} exceeds hard cap of {MAX_TOTAL_QUESTIONS}"
        )

    return len(errors) == 0, errors, stats


def make_valid_question(qid: str = "q_001", **overrides: Any) -> dict[str, Any]:
    q: dict[str, Any] = {
        "id": qid,
        "chapter": "ch6",
        "source": "predicted_calc",
        "isNumerical": True,
        "gValue": 9.8,
        "verifiedByPython": True,
        "pythonCheckRef": "scripts/math_checks/sample.py::check_001",
        "stem": f"Question {qid}: A 2.0 kg object moves at $v = 3.0\\text{{ m/s}}$. What is its kinetic energy?",
        "options": ["$3.0\\text{ J}$", "$6.0\\text{ J}$", "$9.0\\text{ J}$", "$18.0\\text{ J}$"],
        "correctIndex": 2,
        "explanationAr": (
            "نستخدم قانون الطاقة الحركية (Kinetic Energy): نضرب نصف الكتلة في مربع السرعة. "
            "بما أن الكتلة $m = 2.0\\text{ kg}$ والسرعة $v = 3.0\\text{ m/s}$ فإن الناتج "
            "$$K = \\frac{1}{2}(2)(3^2) = 9.0\\text{ J}$$."
        ),
        "whyWrong": {
            "0": "هنا تم نسيان ضرب السرعة في نفسها والقسمة خطأً.",
            "1": "هذا ناتج ضرب الكتلة في السرعة فقط بدون تربيع أو نصف.",
            "3": "هذا ناتج $mv^2$ مع نسيان عامل $\\frac{1}{2}$ الأساسي.",
        },
    }
    q.update(overrides)
    return q


def run_self_tests() -> int:
    def create_env(tmp: Path) -> tuple[Path, Path]:
        data_dir = tmp / "data"
        public_dir = tmp / "public"
        (data_dir / "questions").mkdir(parents=True)
        (data_dir / "exams").mkdir(parents=True)
        (data_dir / "lessons").mkdir(parents=True)
        (public_dir / "assets" / "images" / "ch4").mkdir(parents=True)
        (public_dir / "assets" / "images" / "ch4" / "ok.png").write_bytes(b"\x89PNG\r\n\x1a\nOK")
        (data_dir / "glossary.json").write_text("[]", encoding="utf-8")
        return data_dir, public_dir

    def run_case(
        name: str,
        setup_fn,
        expect_pass: bool,
        expected_substr: str | None = None,
    ) -> tuple[bool, str]:
        with tempfile.TemporaryDirectory() as tmp_str:
            data_dir, public_dir = create_env(Path(tmp_str))
            setup_fn(data_dir, public_dir)
            ok, errs, _ = verify_repository(data_dir, public_dir)
            if ok != expect_pass:
                return False, f"Self-test '{name}': expected ok={expect_pass}, got ok={ok}, errs={errs}"
            if expected_substr and not any(expected_substr in e for e in errs):
                return (
                    False,
                    f"Self-test '{name}': expected error containing {expected_substr!r}, got {errs}",
                )
            return True, f"PASS: {name}"

    cases = [
        (
            "valid_fixture_passes",
            lambda d, p: (d / "questions" / "ch6.json").write_text(
                json.dumps([make_valid_question("q1")], ensure_ascii=False),
                encoding="utf-8",
            ),
            True,
            None,
        ),
        (
            "rejects_garbled_eth_char",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps([make_valid_question("q1", stem="Force ð = 5 N")], ensure_ascii=False),
                encoding="utf-8",
            ),
            False,
            "corrupted character",
        ),
        (
            "rejects_pua_char",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps([make_valid_question("q1", stem="Symbol \uE001 here")], ensure_ascii=False),
                encoding="utf-8",
            ),
            False,
            "Private Use Area",
        ),
        (
            "rejects_unbalanced_inline_dollar",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps([make_valid_question("q1", stem="Find $v = 5 m/s")], ensure_ascii=False),
                encoding="utf-8",
            ),
            False,
            "unbalanced inline LaTeX",
        ),
        (
            "rejects_unbalanced_display_dollar",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps([make_valid_question("q1", stem="Find $$F = ma")], ensure_ascii=False),
                encoding="utf-8",
            ),
            False,
            "unbalanced display LaTeX",
        ),
        (
            "rejects_numerical_without_python_flag",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps([make_valid_question("q1", verifiedByPython=False)], ensure_ascii=False),
                encoding="utf-8",
            ),
            False,
            "verifiedByPython",
        ),
        (
            "rejects_duplicate_options",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps(
                    [make_valid_question("q1", options=["5 N", "5 n", "10 N", "20 N"])],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "duplicate option",
        ),
        (
            "rejects_invalid_correct_index",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps([make_valid_question("q1", correctIndex=4)], ensure_ascii=False),
                encoding="utf-8",
            ),
            False,
            "invalid 'correctIndex'",
        ),
        (
            "rejects_orphan_shown_below",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps(
                    [make_valid_question("q1", stem="Find the tension as shown below.")],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "visual trigger word",
        ),
        (
            "rejects_orphan_utube",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps(
                    [make_valid_question("q1", stem="A U-tube contains water and oil.")],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "visual trigger word",
        ),
        (
            "accepts_visual_with_existing_image",
            lambda d, p: (d / "questions" / "ok.json").write_text(
                json.dumps(
                    [
                        make_valid_question(
                            "q1",
                            stem="Find the tension as shown below.",
                            imagePath="./assets/images/ch4/ok.png",
                        )
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            True,
            None,
        ),
        (
            "accepts_visual_with_valid_svg",
            lambda d, p: (d / "questions" / "ok.json").write_text(
                json.dumps(
                    [
                        make_valid_question(
                            "q1",
                            stem="A pivoted rod is balanced.",
                            svgDiagram='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><line x1="10" y1="25" x2="90" y2="25" stroke="#111827"/></svg>',
                        )
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            True,
            None,
        ),
        (
            "rejects_broken_image_path",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps(
                    [
                        make_valid_question(
                            "q1",
                            stem="Find force in figure.",
                            imagePath="./assets/images/ch4/missing.png",
                        )
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "does not exist",
        ),
        (
            "rejects_absolute_image_path",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps(
                    [
                        make_valid_question(
                            "q1",
                            stem="Find force in figure.",
                            imagePath="/assets/images/ch4/ok.png",
                        )
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "absolute '/' path",
        ),
        (
            "rejects_duplicate_id",
            lambda d, p: (d / "questions" / "dup.json").write_text(
                json.dumps(
                    [
                        make_valid_question("dup_1", stem="First unique question text?"),
                        make_valid_question("dup_1", stem="Second unique question text?"),
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "duplicate question id",
        ),
        (
            "rejects_duplicate_stem",
            lambda d, p: (d / "questions" / "dup.json").write_text(
                json.dumps(
                    [
                        make_valid_question("q1", stem="Same stem text here?"),
                        make_valid_question("q2", stem="  same   stem text here? "),
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "duplicate question stem",
        ),
        (
            "rejects_bank_exam_overlap",
            lambda d, p: (
                (d / "questions" / "bank.json").write_text(
                    json.dumps([make_valid_question("q_shared", stem="Shared stem?")], ensure_ascii=False),
                    encoding="utf-8",
                ),
                (d / "exams" / "exam1.json").write_text(
                    json.dumps(
                        {"id": "exam1", "questions": [make_valid_question("q_exam", stem="Shared stem?")]},
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                ),
            ),
            False,
            "Bank/Exam stem overlap",
        ),
        (
            "rejects_over_450_cap",
            lambda d, p: (d / "questions" / "many.json").write_text(
                json.dumps(
                    [make_valid_question(f"q_{i}", stem=f"Unique question #{i}?") for i in range(451)],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "exceeds hard cap of 450",
        ),
        (
            "rejects_short_explanation",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps([make_valid_question("q1", explanationAr="شرح قصير جدًا.")], ensure_ascii=False),
                encoding="utf-8",
            ),
            False,
            "explanationAr",
        ),
        (
            "rejects_missing_why_wrong",
            lambda d, p: (d / "questions" / "bad.json").write_text(
                json.dumps(
                    [
                        make_valid_question(
                            "q1",
                            whyWrong={"0": "سبب خطأ الخيار الأول فقط."},
                        )
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            ),
            False,
            "'whyWrong' missing breakdown",
        ),
    ]

    failures = 0
    for name, setup_fn, expect_pass, substr in cases:
        passed, msg = run_case(name, setup_fn, expect_pass, substr)
        print(msg)
        if not passed:
            failures += 1

    print(f"\nSelf-test summary: {len(cases) - failures}/{len(cases)} passed.")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Automated QA gate for Phys 103 Second.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("src/data"),
        help="Path to JSON data directory (default: src/data)",
    )
    parser.add_argument(
        "--public-dir",
        type=Path,
        default=Path("public"),
        help="Path to public assets directory (default: public)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in verification self-tests against temporary fixtures",
    )
    args = parser.parse_args()

    if args.self_test:
        return run_self_tests()

    ok, errors, stats = verify_repository(args.data_dir, args.public_dir)
    print(
        f"Scanned {stats['json_files']} JSON file(s) | "
        f"Questions: {stats['total_questions']}/{MAX_TOTAL_QUESTIONS} "
        f"(bank={stats['bank_questions']}, exams={stats['exam_questions']}, "
        f"lesson_checks={stats['lesson_check_questions']})"
    )

    if ok:
        print("PASS: All verification checks passed (0 errors).")
        return 0

    print(f"FAIL: {len(errors)} violation(s) found:")
    for err in errors:
        print(f"  [FAIL] {err}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
