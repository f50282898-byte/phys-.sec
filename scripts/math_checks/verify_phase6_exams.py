"""Phase 6 Independent Math, Schema & Zero-Overlap Verification Script.

Verifies every single numerical calculation across all 4 standalone exams
(`exam_1.json` through `exam_4.json`, 60 questions total), confirms exact
exam titles, chapter distributions, and 0% overlap with `questions/` and `lessons/`.
"""

import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "src" / "data"
EXAMS_DIR = DATA_DIR / "exams"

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

EXPECTED_TITLES = {
    "exam_1.json": ("exam_1", "امتحان أسئلة سنوات", 14, 1),
    "exam_2.json": ("exam_2", "امتحان متوقع 1", 13, 2),
    "exam_3.json": ("exam_3", "امتحان متوقع 2", 13, 2),
    "exam_4.json": ("exam_4", "امتحان متوقع 3", 14, 1),
}


def extract_number(option_str: str) -> float:
    s = option_str.strip()
    m_sci = re.search(r"([+-]?\d+(?:\.\d+)?)\s*\\times\s*10\^\{?([+-]?\d+)\}?", s)
    if m_sci:
        return float(m_sci.group(1)) * (10 ** int(m_sci.group(2)))
    m_num = re.search(r"([+-]?\d+(?:\.\d+)?)", s)
    if m_num:
        return float(m_num.group(1))
    raise ValueError(f"Cannot parse numerical value from option: {option_str}")


def assert_close(qid: str, got: float, expected: float, rel_tol: float = 0.012, abs_tol: float = 0.02):
    if abs(expected) < 1e-9:
        ok = abs(got - expected) <= abs_tol
    else:
        ok = abs(got - expected) <= max(abs_tol, rel_tol * abs(expected))
    assert ok, f"[{qid}] mismatch: option={got}, python={expected}"


def norm_stem(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def verify_all_math(all_qs: dict[str, dict]) -> None:
    expected = {
        # Exam 1 (14 calc + 1 theory: exam1_q01)
        "exam1_q02": 55.0 / (22.0 * 10.0),
        "exam1_q03": 6.3 / 3.5,
        "exam1_q04": (45.0 * 0.50 - 30.0 * 0.50) / 0.15,
        "exam1_q05": -0.5 * 1100.0 * ((144.0 / 3.6) ** 2),
        "exam1_q06": (1.13e5 - 1.01e5) / (10.0 * 0.25),
        "exam1_q07": 2.5 * ((0.08 / 0.04) ** 2),
        "exam1_q08": 9900.0 / (55.0 * 10.0),
        "exam1_q09": abs(63.0 - 9.0 * 10.0 * math.sin(math.radians(30.0))),
        "exam1_q10": (1.0 - 0.32) * 1000.0,
        "exam1_q11": (150.0 * 9.8) / (math.pi * (0.08**2)),
        "exam1_q12": (2400.0 - 1000.0) * 7.0e-5 * 10.0,
        "exam1_q13": 1.01e5 + 1025.0 * 9.8 * 52.0,
        "exam1_q14": math.sqrt(180.0 / (0.25 / 5.0)),
        "exam1_q15": 1.80e-2 * ((25.0 / 75.0) ** 2),

        # Exam 2 (13 calc + 2 theory: exam2_q08, exam2_q10)
        "exam2_q01": 58.0,
        "exam2_q02": 10.0 * (math.sin(math.radians(37.0)) - 0.20 * math.cos(math.radians(37.0))),
        "exam2_q03": (70.0 * math.cos(math.radians(60.0)) - 10.0) * 9.0,
        "exam2_q04": math.sqrt(2.0 * 10.0 * (16.0 - 7.0)),
        "exam2_q05": (180.0 * 10.0 * 15.0) / 30.0,
        "exam2_q06": -0.70 * 85.0 * math.sin(math.radians(30.0)),
        "exam2_q07": +0.30 * 50.0 - 0.50 * 20.0,
        "exam2_q09": ((62.8 * 10.0 * 2.4) / (math.pi * (1.0e-3) ** 2 * 2.0e11)) * 1000.0,
        "exam2_q11": (90.0 * 10.0) / 225.0e-4,
        "exam2_q12": 0.82 * 850.0,
        "exam2_q13": 3.10e5 - 0.5 * 1000.0 * (10.0**2 - 4.0**2),
        "exam2_q14": math.sqrt(1.9e11 / 7600.0),
        "exam2_q15": (2.0 * 2.5) / 0.25,

        # Exam 3 (13 calc + 2 theory: exam3_q13, exam3_q15)
        "exam3_q01": math.degrees(math.atan(0.58)),
        "exam3_q02": 90.0 * (5.0 / 15.0),
        "exam3_q03": -7.0 * 10.0 * 12.0 * math.sin(math.radians(30.0)),
        "exam3_q04": -0.5 * 1600.0 * ((72.0 / 3.6) ** 2),
        "exam3_q05": (800.0 * (108.0 / 3.6)) / 746.0,
        "exam3_q06": -0.50 * 95.0 * math.sin(math.radians(53.0)),
        "exam3_q07": +0.5 * 40.0 - 1.0 * 50.0 * math.sin(math.radians(30.0)) - 1.5 * 20.0,
        "exam3_q08": (6.0e-4 * 1.0e11) / 2.5,
        "exam3_q09": (7.2e4 / 1.6e8) * 1e4,
        "exam3_q10": (1.0 - 900.0 / 1200.0) * 100.0,
        "exam3_q11": 0.420 / (3.5 * 60.0),
        "exam3_q12": 1.2 * ((7.5 / 2.5) ** 2),
        "exam3_q14": (math.sqrt(2.25e9 / 1000.0) * 1.80) / 2.0,

        # Exam 4 (14 calc + 1 theory: exam4_q15)
        "exam4_q01": (150.0 * math.cos(math.radians(37.0))) / (300.0 + 150.0 * math.sin(math.radians(37.0))),
        "exam4_q02": 5.0 * (10.0 - (50.0 - 30.0) / 15.0),
        "exam4_q03": math.sqrt((2.0 / 6.0) * (300.0 - 108.0)),
        "exam4_q04": 3.6 / 0.45,
        "exam4_q05": math.sqrt(2.0 * 10.0 * (0.80 - 0.35)),
        "exam4_q06": -60.0 * 0.5 + 20.0 * 0.5 + 30.0 * 1.5,
        "exam4_q07": (30.0 * 15.0) / 25.0,
        "exam4_q08": 60.0 + 25.0 - 15.0,
        "exam4_q09": 3.0 * ((2.0 * 2.0) / (2.0**2)),
        "exam4_q10": (72.0 / (72.0 - 54.0)) * 900.0,
        "exam4_q11": (0.60 * 0.50) * (8.5 - 1.0) * 1.01e5,
        "exam4_q12": 2.50e5 - 0.5 * 1000.0 * ((1.5 * 4.0) ** 2 - 1.5**2),
        "exam4_q13": (1025.0 - 650.0) * 0.80,
        "exam4_q14": math.sqrt(90.0 / (0.075 / 3.0)) / 0.40,
    }

    calc_ids = {qid for qid, q in all_qs.items() if q["type"] == "calculation"}
    assert calc_ids == set(expected.keys()), f"Calc ID mismatch: {calc_ids ^ set(expected.keys())}"

    for qid, exp_val in expected.items():
        q = all_qs[qid]
        got = extract_number(q["options"][q["correctIndex"]])
        assert_close(qid, got, exp_val)


def main() -> None:
    # Load non-exam stems & IDs to enforce 0% overlap
    other_ids = set()
    other_stems = set()
    for folder in ("questions", "lessons"):
        for p in (DATA_DIR / folder).glob("*.json"):
            data = json.loads(p.read_text(encoding="utf-8"))
            items = data if isinstance(data, list) else data.get("checkQuestions", [])
            for q in items:
                if isinstance(q, dict) and q.get("id"):
                    other_ids.add(q["id"])
                    other_stems.add(norm_stem(q["stem"]))

    all_exam_qs = {}
    exam_stems = set()

    for idx_file, (fname, (eid, title, n_calc, n_theory)) in enumerate(EXPECTED_TITLES.items(), start=1):
        path = EXAMS_DIR / fname
        assert path.exists(), f"Missing {path}"
        obj = json.loads(path.read_text(encoding="utf-8"))
        assert obj["id"] == eid, f"{fname}: expected id {eid}"
        assert obj["titleAr"] == title, f"{fname}: expected titleAr {title}"
        assert obj["durationSeconds"] == 2400, f"{fname}: expected 2400s"
        qs = obj["questions"]
        assert len(qs) == 15, f"{fname}: expected 15 questions, got {len(qs)}"

        types = Counter(q["type"] for q in qs)
        assert types["calculation"] == n_calc and types["theory"] == n_theory, f"{fname}: bad type split {types}"

        if idx_file >= 2:
            ch_counts = Counter(q["chapter"] for q in qs)
            assert dict(ch_counts) == {4: 2, 6: 3, 8: 2, 9: 2, 10: 4, 11: 2}, f"{fname}: bad chapter split {dict(ch_counts)}"

        for qnum, q in enumerate(qs, start=1):
            missing = REQUIRED_KEYS - set(q.keys())
            assert not missing, f"[{q.get('id')}] missing keys: {missing}"
            exp_id = f"exam{idx_file}_q{qnum:02d}"
            assert q["id"] == exp_id, f"Expected {exp_id}, got {q['id']}"
            assert q["category"] == "mock_exam"
            assert q["verifiedByPython"] is True
            assert len(q["options"]) == 4 and len(set(q["options"])) == 4
            assert q["correctIndex"] in (0, 1, 2, 3)
            assert isinstance(q["whyWrong"], list) and len(q["whyWrong"]) == 4
            assert len(q["explanation"].strip()) >= 80
            ns = norm_stem(q["stem"])
            assert q["id"] not in other_ids, f"ID overlap with bank/lessons: {q['id']}"
            assert ns not in other_stems, f"Stem overlap with bank/lessons: {q['id']}"
            assert ns not in exam_stems, f"Duplicate stem inside exams: {q['id']}"
            exam_stems.add(ns)
            all_exam_qs[q["id"]] = q

    assert len(all_exam_qs) == 60
    verify_all_math(all_exam_qs)
    print("OK: Phase 6 exam checks passed (4 exams x 15 Qs = 60/60 verified, 54 calc + 6 theory, 0% overlap).")


if __name__ == "__main__":
    main()
