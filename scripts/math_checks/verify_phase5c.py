"""Phase 5C Independent Math & Schema Verification Script.

Computes every single question in `bank_ch8.json` (40) and `bank_ch9.json` (40)
from scratch in Python and asserts exact match against `options[correctIndex]`.
"""

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CH8_PATH = ROOT / "src" / "data" / "questions" / "bank_ch8.json"
CH9_PATH = ROOT / "src" / "data" / "questions" / "bank_ch9.json"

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


def check_schema(qs: list, expected_chapter: int, prefix: str, count: int):
    assert len(qs) == count, f"Expected {count} items in {prefix}, found {len(qs)}"
    seen_ids = set()
    seen_stems = set()
    idx_counts = {0: 0, 1: 0, 2: 0, 3: 0}
    for i, q in enumerate(qs, start=1):
        missing = REQUIRED_KEYS - set(q.keys())
        assert not missing, f"[{q.get('id')}] missing keys: {missing}"
        expected_id = f"{prefix}_{i:02d}"
        assert q["id"] == expected_id, f"Expected id {expected_id}, got {q['id']}"
        assert q["id"] not in seen_ids, f"Duplicate id {q['id']}"
        seen_ids.add(q["id"])
        assert q["stem"] not in seen_stems, f"Duplicate stem in {q['id']}"
        seen_stems.add(q["stem"])
        assert q["chapter"] == expected_chapter, f"[{q['id']}] wrong chapter {q['chapter']}"
        assert q["category"] == "predicted_calc", f"[{q['id']}] wrong category {q['category']}"
        assert q["type"] == "calculation", f"[{q['id']}] wrong type {q['type']}"
        assert q["verifiedByPython"] is True, f"[{q['id']}] verifiedByPython must be True"
        assert isinstance(q["options"], list) and len(q["options"]) == 4
        assert len(set(q["options"])) == 4, f"[{q['id']}] duplicate options"
        cidx = q["correctIndex"]
        assert cidx in (0, 1, 2, 3), f"[{q['id']}] invalid correctIndex {cidx}"
        idx_counts[cidx] += 1
        assert isinstance(q["whyWrong"], list) and len(q["whyWrong"]) == 4, f"[{q['id']}] whyWrong must be length 4"
        assert len(q["explanation"].strip()) >= 80, f"[{q['id']}] explanation too short"
        assert isinstance(q["keywords"], list) and len(q["keywords"]) >= 1
    assert all(v >= 6 for v in idx_counts.values()), f"Unbalanced correctIndex spread in {prefix}: {idx_counts}"


def verify_ch8(qs: list) -> None:
    expected = {}
    # 01-02: zero torque
    expected["bank_ch8_01"] = 0.0
    expected["bank_ch8_02"] = 0.0
    # 03-06: magnitude tau = r F sin(theta)
    expected["bank_ch8_03"] = 0.50 * 80.0 * math.sin(math.radians(30.0))
    expected["bank_ch8_04"] = 0.60 * 120.0 * math.sin(math.radians(53.0))
    expected["bank_ch8_05"] = 1.8 * 45.0 * math.sin(math.radians(37.0))
    expected["bank_ch8_06"] = 0.80 * 100.0 * math.sin(math.radians(60.0))
    # 07-12: signed torque
    expected["bank_ch8_07"] = -1.5 * 40.0 * math.sin(math.radians(90.0))
    expected["bank_ch8_08"] = -0.50 * 60.0 * math.sin(math.radians(30.0))
    expected["bank_ch8_09"] = -0.80 * 50.0 * math.sin(math.radians(53.0))
    expected["bank_ch8_10"] = +2.0 * 35.0 * math.sin(math.radians(90.0))
    expected["bank_ch8_11"] = +0.40 * 90.0 * math.sin(math.radians(30.0))
    expected["bank_ch8_12"] = +0.60 * 75.0 * math.sin(math.radians(37.0))

    # 13-18: perpendicular forces on massless 100 cm rod
    def rod_net(piv_cm, flist):
        tot = 0.0
        for pos, dstr, Fv in flist:
            if pos == piv_cm:
                continue
            r = abs(pos - piv_cm) / 100.0
            sgn = (+1 if dstr == "down" else -1) if pos < piv_cm else (+1 if dstr == "up" else -1)
            tot += sgn * r * Fv
        return tot

    expected["bank_ch8_13"] = rod_net(0, [(30, "up", 40.0), (80, "down", 25.0)])
    expected["bank_ch8_14"] = rod_net(20, [(0, "down", 30.0), (70, "down", 20.0)])
    expected["bank_ch8_15"] = rod_net(50, [(10, "down", 25.0), (50, "down", 90.0), (90, "down", 40.0)])
    expected["bank_ch8_16"] = rod_net(40, [(0, "up", 30.0), (40, "up", 50.0), (100, "up", 45.0)])
    expected["bank_ch8_17"] = rod_net(30, [(10, "down", 50.0), (60, "up", 30.0), (90, "down", 40.0)])
    expected["bank_ch8_18"] = rod_net(60, [(20, "up", 25.0), (60, "down", 80.0), (100, "down", 35.0)])

    # 19-24: angled forces on massless rod
    expected["bank_ch8_19"] = +1.0 * 40.0 * math.sin(math.radians(30.0)) - 2.0 * 15.0
    expected["bank_ch8_20"] = +1.0 * 20.0 + 1.0 * 50.0 * math.sin(math.radians(37.0)) - 2.0 * 25.0
    expected["bank_ch8_21"] = -2.0 * 15.0 + 1.0 * 50.0 * math.sin(math.radians(53.0)) + 2.0 * 40.0 * math.sin(math.radians(30.0))
    expected["bank_ch8_22"] = +0.5 * 30.0 + 1.0 * 50.0 * math.sin(math.radians(53.0)) - 1.5 * 40.0 * math.sin(math.radians(30.0))
    expected["bank_ch8_23"] = -2.0 * 40.0 * math.sin(math.radians(30.0)) + 3.0 * 50.0 * math.sin(math.radians(37.0)) - 4.0 * 20.0
    expected["bank_ch8_24"] = +1.0 * 60.0 * math.sin(math.radians(30.0)) - 1.0 * 25.0 * math.sin(math.radians(53.0)) + 1.5 * 30.0

    # 25-32: uniform rod WITH own weight
    def uniform_net(m_rod, Lm, pivm, g, ext):
        c = Lm / 2.0
        w = m_rod * g
        tw = (+1 if c < pivm else -1) * abs(c - pivm) * w
        te = 0.0
        for pos, d, Fv in ext:
            sgn = (+1 if d == "down" else -1) if pos < pivm else (+1 if d == "up" else -1)
            te += sgn * abs(pos - pivm) * Fv
        return tw + te

    expected["bank_ch8_25"] = uniform_net(4.0, 2.0, 0.5, 10.0, [(0.0, "down", 20.0), (2.0, "up", 30.0)])
    expected["bank_ch8_26"] = uniform_net(6.0, 2.0, 0.4, 10.0, [(1.6, "up", 30.0)])
    expected["bank_ch8_27"] = uniform_net(5.0, 1.0, 0.2, 10.0, [(0.0, "down", 40.0), (1.0, "down", 10.0)])
    expected["bank_ch8_28"] = uniform_net(8.0, 2.0, 1.4, 10.0, [(0.2, "up", 25.0), (2.0, "down", 30.0)])
    expected["bank_ch8_29"] = uniform_net(3.0, 2.0, 0.0, 10.0, [(2.0, "up", 25.0)])
    expected["bank_ch8_30"] = uniform_net(5.0, 2.0, 0.6, 9.8, [(1.8, "up", 35.0)])
    expected["bank_ch8_31"] = uniform_net(10.0, 1.0, 0.3, 10.0, [(0.0, "down", 50.0), (0.8, "up", 40.0)])
    expected["bank_ch8_32"] = uniform_net(4.0, 2.0, 1.5, 9.8, [(0.5, "down", 15.0), (2.0, "up", 20.0)])

    # 33-36: unknown force F2
    expected["bank_ch8_33"] = (70.0 - 0.5 * 60.0) / 1.0
    expected["bank_ch8_34"] = (80.0 * 0.3 - (-16.0)) / 0.5
    expected["bank_ch8_35"] = (45.0 * 1.0) / 1.5
    expected["bank_ch8_36"] = (30.0 * 1.0 - (-50.0)) / 2.0

    # 37-40: lever arm / mark x
    expected["bank_ch8_37"] = 30.0 / (50.0 * math.sin(math.radians(30.0)))
    expected["bank_ch8_38"] = 50.0 + (30.0 * 40.0) / 40.0
    expected["bank_ch8_39"] = 40.0 + (60.0 * 25.0) / 30.0
    expected["bank_ch8_40"] = 30.0 - (20.0 * 20.0) / 40.0

    for q in qs:
        qid = q["id"]
        got = extract_number(q["options"][q["correctIndex"]])
        assert_close(qid, got, expected[qid])


def verify_ch9(qs: list) -> None:
    expected = {}
    # 01-06: seesaw / beam balance
    expected["bank_ch9_01"] = 5.0 / 2.0
    expected["bank_ch9_02"] = 1.5 / 4.5
    expected["bank_ch9_03"] = (120.0 * 2.5) / (180.0 + 120.0)
    expected["bank_ch9_04"] = (12.0 * 0.5) / 1.0
    expected["bank_ch9_05"] = 40.0 + (0.60 * 30.0 - 0.40 * 10.0) / 0.80
    expected["bank_ch9_06"] = (32.0 * 1.5) / 24.0

    # 07-10: 3-force pivoted rod balance
    expected["bank_ch9_07"] = (20.0 * 0.40 - 10.0 * 0.30) / 0.20
    expected["bank_ch9_08"] = (30.0 * 0.30 + 15.0 * 0.40) / 0.30
    expected["bank_ch9_09"] = (40.0 * 0.30 - 10.0 * 0.30) / 0.50
    expected["bank_ch9_10"] = (40.0 * 0.30 - 12.0 * 0.50) / 0.40

    # 11-14: pivot normal force N
    expected["bank_ch9_11"] = 25.0 + 15.0 + 35.0
    expected["bank_ch9_12"] = 40.0 + 55.0 - 15.0
    expected["bank_ch9_13"] = 4.0 * 10.0 + 30.0 + 20.0
    expected["bank_ch9_14"] = 5.0 * 9.8 + 21.0 - 10.0

    # 15-20: stress & strain
    expected["bank_ch9_15"] = 1.8e4 / (2.0e-2 * 3.0e-2)
    expected["bank_ch9_16"] = 1256.0 / (math.pi * (2.0e-3)**2)
    expected["bank_ch9_17"] = 4.0e7 * 5.0e-4
    expected["bank_ch9_18"] = 1.5e-3 / 3.0
    expected["bank_ch9_19"] = 0.0025 * 4.0 * 1000.0
    expected["bank_ch9_20"] = 6.0e7 / 2.0e11

    # 21-28: Young's modulus & cylindrical wire stretch
    expected["bank_ch9_21"] = ((50.0 * 10.0 * 2.5) / (math.pi * (1.0e-3)**2 * 2.0e11)) * 1000.0
    expected["bank_ch9_22"] = ((80.0 * 10.0 * 3.0) / (math.pi * (2.0e-3)**2 * 1.0e11)) * 1000.0
    expected["bank_ch9_23"] = ((100.0 * 9.8 * 2.0) / (math.pi * (1.0e-3)**2 * 1.1e11)) * 1000.0
    expected["bank_ch9_24"] = (40.0 * 10.0 * 2.0) / (math.pi * (1.0e-3)**2 * 2.0e-3)
    expected["bank_ch9_25"] = ((2.0e11 * math.pi * (1.5e-3)**2 * 1.4e-3) / 2.2) / 10.0
    expected["bank_ch9_26"] = ((4.0e4 * 5.0) / (2.0e11 * 2.5e-3)) * 1e4
    A27 = (1570.0 * 3.0) / (2.0e11 * 3.0e-3)
    expected["bank_ch9_27"] = 2.0 * math.sqrt(A27 / math.pi) * 1000.0
    expected["bank_ch9_28"] = ((440.0 * 4.0) / (2.0e-6 * 1.1e11)) * 1000.0

    # 29-34: Hooke's law & spring constant
    expected["bank_ch9_29"] = (4.0e-4 * 2.0e11) / 2.0
    expected["bank_ch9_30"] = (5.0e-6 * 1.0e11) / 2.5
    expected["bank_ch9_31"] = (1.5e-4 * 7.0e10) / 3.0
    expected["bank_ch9_32"] = ((3.0e-4 * 2.0e11) / 1.5) * 0.60e-3
    expected["bank_ch9_33"] = 2.0 * (2.0 / 4.0)
    expected["bank_ch9_34"] = 1.5 * (3.0 / 0.25)

    # 35-40: fracture & ultimate strength
    expected["bank_ch9_35"] = (4.5e4 / 1.5e8) * 1e4
    expected["bank_ch9_36"] = (6.0e4 / 1.2e8) * 1e4
    expected["bank_ch9_37"] = (9.6e4 / 4.0e8) * 1e4
    expected["bank_ch9_38"] = 5.0e-4 * 1.7e8
    expected["bank_ch9_39"] = (5.0e8 * math.pi * (2.0e-3)**2) / 10.0
    expected["bank_ch9_40"] = (2.0e8 * math.pi * (2.0e-3)**2) / 9.8

    for q in qs:
        qid = q["id"]
        got = extract_number(q["options"][q["correctIndex"]])
        assert_close(qid, got, expected[qid])


def main() -> None:
    ch8 = json.loads(CH8_PATH.read_text(encoding="utf-8"))
    ch9 = json.loads(CH9_PATH.read_text(encoding="utf-8"))
    check_schema(ch8, 8, "bank_ch8", 40)
    check_schema(ch9, 9, "bank_ch9", 40)
    verify_ch8(ch8)
    verify_ch9(ch9)
    print("OK: Phase 5C math & schema checks passed (40 Ch8 + 40 Ch9 = 80/80 verified).")


if __name__ == "__main__":
    main()
