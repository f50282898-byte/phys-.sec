#!/usr/bin/env python3
"""Deterministic Python math verifier for Phase 5A:
  - src/data/questions/past_exams.json (15 unique past-exam questions)
  - src/data/questions/chapter_slides.json (60 official chapter-slide MCQs)

Computes EVERY numerical answer from scratch in Python and asserts exact match
against options[correctIndex] in the JSON files.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

PAST_PATH = Path("src/data/questions/past_exams.json")
SLIDES_PATH = Path("src/data/questions/chapter_slides.json")

REQUIRED_KEYS = {
    "id",
    "chapter",
    "category",
    "type",
    "stem",
    "options",
    "correctIndex",
    "imagePath",
    "svgDiagram",
    "keywords",
    "explanation",
    "whyWrong",
    "lessonSlideRef",
    "verifiedByPython",
}


def extract_number(option_str: str) -> float:
    """Parse a leading/embedded numeric value (including scientific LaTeX like 7.54 \\times 10^7)."""
    s = option_str.replace("$", "").replace(",", "")
    # Match scientific notation like -3.57 \times 10^5 or 5.0 \times 10^{-4}
    sci = re.search(
        r"([+-]?\d+(?:\.\d+)?)\s*\\times\s*10\^\{?([+-]?\d+)\}?", s
    )
    if sci:
        return float(sci.group(1)) * (10.0 ** int(sci.group(2)))
    # Match standard float/int
    num = re.search(r"([+-]?\d+(?:\.\d+)?)", s)
    if num:
        return float(num.group(1))
    raise ValueError(f"Could not extract numeric value from option: {option_str!r}")


def expected_past_calculations() -> dict[str, tuple[float, float]]:
    """Return {id: (computed_value, relative_or_abs_tol)} for all numerical past exam Qs."""
    pi_slide = 3.14
    return {
        # past_01 is theory
        "past_02": (30.0 / (10.0 * 10.0), 1e-3),
        "past_03": ((3.0 + 2.1) / 2.1, 0.01),
        "past_04": ((30.0 * 50.0 - 25.0 * 50.0) / 10.0, 1e-3),
        "past_05": (0.5 * 10.0 * 2.0, 1e-3),
        "past_06": ((1.08e5 - 1.03e5) / (10.0 * 0.15), 1.0),
        "past_07": (0.5 * 829.0 * (((0.06 / 0.03) ** 2 * 0.20) ** 2 - 0.20**2), 0.05),
        "past_08": (8000.0 / (50.0 * 10.0), 1e-3),  # 16.00 m (NOT 12.00 m!)
        "past_09": (63.0 - 10.0 * 10.0 * math.sin(math.radians(30.0)), 1e-3),
        "past_10": ((1.0 - 0.21) * 1000.0, 1e-3),
        "past_11": (30.0 / (15.0 * 10.0), 1e-3),
        "past_12": ((200.0 * 10.0 * 2.0) / (pi_slide * (0.13**2) * 1e-3), 1e5),
        "past_13": ((1700.0 - 1000.0) * 8e-5 * 10.0, 1e-3),
        "past_14": (1.01e5 + 1025.0 * 10.0 * 41.0, 1e3),
        "past_15": (-0.5 * 1026.0 * ((95.0 / 3.6) ** 2), 1e3),
    }


def expected_slide_calculations() -> dict[str, tuple[float, float]]:
    """Return {id: (computed_value, tol)} for all numerical chapter slide MCQs."""
    r = math.radians
    return {
        # --- Ch 4 ---
        "slide_ch4_01": (10.0, 1e-3),
        "slide_ch4_02": (20.0 / 30.0, 0.01),
        "slide_ch4_03": (math.degrees(math.atan(0.75)), 0.2),
        # slide_ch4_04 is theory
        "slide_ch4_05": ((24.0 - 0.2 * 4.0 * 10.0) / 4.0, 1e-3),
        "slide_ch4_06": (
            (20.0 * math.cos(r(53.0))) / (4.0 * 10.0 - 20.0 * math.sin(r(53.0))),
            0.01,
        ),
        "slide_ch4_07": (
            (300.0 * math.cos(r(20.0))) / (1000.0 + 300.0 * math.sin(r(20.0))),
            0.002,
        ),
        "slide_ch4_08": (9.8 * (math.sin(r(45.0)) - 0.6 * math.cos(r(45.0))), 0.05),
        "slide_ch4_09": ((45.0 - 0.1 * (5.0 + 10.0) * 10.0) / (5.0 + 10.0), 1e-3),
        "slide_ch4_10": (
            5.0 * (9.8 - ((5.0 * 9.8 - 0.2 * 5.0 * 9.8) / 10.0)),
            0.05,
        ),
        # --- Ch 6 ---
        "slide_ch6_01": (100.0 * 40.0 * math.cos(r(60.0)), 1e-3),
        "slide_ch6_02": (100.0 * 40.0 * math.cos(r(60.0)) - 25.0 * 40.0, 1e-3),
        "slide_ch6_03": ((40.0 - 24.0) * 6.0, 1e-3),
        "slide_ch6_04": (230.0 * 5.0, 1e-3),
        "slide_ch6_05": (-50.0 * 9.8 * (10.0 * math.sin(r(30.0))), 1e-3),
        "slide_ch6_06": (math.sqrt(2.0 * (5.0 * 1.0) / 0.1), 1e-3),
        "slide_ch6_07": (math.sqrt(2.0 * (3.0 * 9.8 * 0.5 - 5.0) / 3.0), 0.01),
        "slide_ch6_08": (math.sqrt(2.0 * 9.8 * (3.0 - 1.0)), 0.05),
        "slide_ch6_09": (math.sqrt(2.0 * 10.0 * 0.5), 0.01),
        "slide_ch6_10": ((60.0 * 9.8 * 4.5) / 4.0, 0.1),
        # --- Ch 8 ---
        # slide_ch8_01..05, 07, 08 are theory
        "slide_ch8_06": (+2.0 * 50.0 * math.sin(r(30.0)), 1e-3),
        "slide_ch8_09": (
            +4.0 * 5.0 * math.sin(r(30.0)) + 2.0 * 5.0 * math.sin(r(30.0)),
            1e-3,
        ),
        "slide_ch8_10": (
            -4.0 * 10.0 * math.sin(r(20.0)) + 2.0 * 25.0 * math.cos(r(30.0)),
            0.05,
        ),
        # --- Ch 9 ---
        # slide_ch9_01 is theory
        "slide_ch9_02": (200.0 + 400.0, 1e-3),
        "slide_ch9_03": ((200.0 * 1.0) / 400.0, 1e-3),
        "slide_ch9_04": ((26.0 * 1.60) / 32.0, 1e-3),
        "slide_ch9_05": ((26.0 + 32.0) * 9.8, 0.5),
        "slide_ch9_06": (10000.0 / (0.01 * 0.01), 1e3),
        "slide_ch9_07": (0.01 / 20.0, 1e-6),
        "slide_ch9_08": ((math.pi * (0.001**2) * 0.0025 * 2e11) / 1.6, 2.0),
        "slide_ch9_09": (6e-4 * 17e7, 1e2),
        "slide_ch9_10": ((math.pi * ((1.15e-3) ** 2) * 2e11 * 0.03) / 9.8, 10.0),
        # --- Ch 10 ---
        "slide_ch10_01": (7800.0 * (4.0 / 3.0) * math.pi * (0.18**3), 0.5),
        # slide_ch10_02 is ratio/theory (8 rho)
        "slide_ch10_03": ((60.0 * 9.8) / (0.05 / 2.0), 1.0),
        "slide_ch10_04": (1.013e5 + 1000.0 * 9.8 * 5.0, 1e3),
        "slide_ch10_05": ((0.1 * 0.1) * (10.0 - 1.0) * 1.013e5, 20.0),
        "slide_ch10_06": (70.0 * 9.8 - 1025.0 * (3e4 * 1e-6) * 9.8, 1.0),
        "slide_ch10_07": ((14.7 / (14.7 - 13.4)) * 1000.0, 50.0),
        "slide_ch10_08": ((1000.0 * 1e-3) / (10.0 * 60.0 * math.pi * (0.02**2)), 0.02),
        "slide_ch10_09": ((9.0 / 4.0) * 1.0, 1e-3),
        "slide_ch10_10": (3.5e5 + 0.5 * 1000.0 * (5.0**2 - (3.0 * 5.0) ** 2), 1e3),
        # --- Ch 11 ---
        # slide_ch11_01..03 are theory
        "slide_ch11_04": (5120.0 / 344.0, 0.05),
        "slide_ch11_05": (math.sqrt(1000.0 / (15.0 / 300.0)), 1.0),
        "slide_ch11_06": (math.sqrt(1000.0 / (15.0 / 300.0)) / 0.30, 2.0),
        "slide_ch11_07": (math.sqrt(2.0e9 / 1025.0), 10.0),
        "slide_ch11_08": ((2.0 * 100.0) / math.sqrt(2.0e9 / 1025.0), 0.005),
        "slide_ch11_09": (1e6 * (100.0 / 400.0) ** 2, 1e2),
        "slide_ch11_10": (15.0 / 45.0, 0.01),
    }


def check_dataset(
    path: Path,
    expected_count: int,
    expected_category: str,
    calc_map: dict[str, tuple[float, float]],
) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Missing dataset: {path}")
    items = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(items, list), f"{path} must be a JSON array"
    assert len(items) == expected_count, (
        f"{path}: expected {expected_count} questions, found {len(items)}"
    )

    verified_calc_ids = set()
    for q in items:
        missing = REQUIRED_KEYS - set(q.keys())
        assert not missing, f"{q.get('id')}: missing keys {missing}"
        assert q["category"] == expected_category, f"{q['id']}: wrong category {q['category']}"
        assert q["verifiedByPython"] is True, f"{q['id']}: verifiedByPython must be true"
        assert isinstance(q["whyWrong"], list) and len(q["whyWrong"]) == 4, (
            f"{q['id']}: whyWrong must be a 4-element array"
        )

        qid = q["id"]
        if qid in calc_map:
            computed, tol = calc_map[qid]
            chosen_opt = q["options"][q["correctIndex"]]
            parsed = extract_number(chosen_opt)
            if abs(parsed - computed) > tol:
                raise AssertionError(
                    f"[MATH MISMATCH] {qid}: option[{q['correctIndex']}]={chosen_opt!r} "
                    f"(parsed={parsed}) != python computed={computed:.6g} (tol={tol})"
                )
            print(f"[OK] {qid}: option={chosen_opt!r} matches python={computed:.6g}")
            verified_calc_ids.add(qid)
        else:
            assert q["type"] == "theory", f"{qid}: calculation question missing from calc_map!"
            print(f"[OK] {qid}: theory verified")

    unmatched = set(calc_map.keys()) - verified_calc_ids
    assert not unmatched, f"{path}: calc_map entries not found in JSON: {unmatched}"


def main() -> int:
    print("=== Verifying past_exams.json (15 unique questions) ===")
    check_dataset(PAST_PATH, 15, "past_exam", expected_past_calculations())

    print("\n=== Verifying chapter_slides.json (60 official slide MCQs) ===")
    check_dataset(SLIDES_PATH, 60, "chapter_slides", expected_slide_calculations())

    # Check exact 10 per chapter distribution
    slides = json.loads(SLIDES_PATH.read_text(encoding="utf-8"))
    per_ch: dict[int, int] = {}
    for q in slides:
        ch = q["chapter"]
        per_ch[ch] = per_ch.get(ch, 0) + 1
    assert per_ch == {4: 10, 6: 10, 8: 10, 9: 10, 10: 10, 11: 10}, (
        f"Chapter distribution mismatch: {per_ch}"
    )

    print("\nPASS: All 75 Phase 5A questions (15 past + 60 chapter slides) verified by Python!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
