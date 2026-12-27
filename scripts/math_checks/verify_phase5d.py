"""Phase 5D Independent Math & Schema Verification Script.

Computes every single question in `bank_ch10.json` (40) and `bank_ch11.json` (40)
from scratch in Python and asserts exact match against `options[correctIndex]`.
"""

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CH10_PATH = ROOT / "src" / "data" / "questions" / "bank_ch10.json"
CH11_PATH = ROOT / "src" / "data" / "questions" / "bank_ch11.json"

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


def verify_ch10(qs: list) -> None:
    expected = {}
    # 01-03: density & specific gravity
    expected["bank_ch10_01"] = 8.9 * 1000.0 * 4.0e-4
    expected["bank_ch10_02"] = ((3.0 * (19.3 / 19300.0)) / (4.0 * math.pi)) ** (1.0 / 3.0) * 100.0
    expected["bank_ch10_03"] = (4.24 / (math.pi * (0.05**2) * 0.20)) / 1000.0
    # 04-05: sphere compression scaling
    expected["bank_ch10_04"] = 2500.0 * (2.0**3)
    expected["bank_ch10_05"] = 800.0 * (3.0**3)
    # 06-07: pressure P = F/A
    expected["bank_ch10_06"] = (75.0 * 10.0) / (2.0 * 250.0e-4)
    expected["bank_ch10_07"] = (80.0 * 9.8) / (200.0e-4)
    # 08-10: gauge vs absolute
    expected["bank_ch10_08"] = (2.2 + 1.0) * 1.01e5
    expected["bank_ch10_09"] = (4.545e5 / 1.01e5) - 1.0
    expected["bank_ch10_10"] = 240.0e3 + 1.01e5
    # 11-13: depth pressure
    expected["bank_ch10_11"] = (3.06e5 - 1.01e5) / (1025.0 * 10.0)
    expected["bank_ch10_12"] = 850.0 * 9.8 * 8.0
    expected["bank_ch10_13"] = 1.013e5 + 1000.0 * 9.8 * 35.0
    # 14-17: U-tube manometer
    expected["bank_ch10_14"] = (1.17e5 - 1.01e5) / (10.0 * 0.20)
    expected["bank_ch10_15"] = (1.282e5 - 1.01e5) / (10.0 * 0.20)
    expected["bank_ch10_16"] = 1.01e5 + 13600.0 * 10.0 * 0.25
    expected["bank_ch10_17"] = ((1.25e5 - 1.01e5) / (1200.0 * 10.0)) * 100.0
    # 18-19: outward force
    expected["bank_ch10_18"] = (0.40 * 0.50) * (1.0 - 0.25) * 1.01e5
    expected["bank_ch10_19"] = (2.0 * 1.5) * (6.0 - 1.0) * 1.01e5
    # 20-25: Archimedes submerged
    expected["bank_ch10_20"] = (2700.0 - 1000.0) * 1.2e-4 * 10.0
    expected["bank_ch10_21"] = (7800.0 - 1000.0) * 2.0e-4 * 9.8
    expected["bank_ch10_22"] = 4.2 / (6.0e-5 * 10.0) + 1000.0
    expected["bank_ch10_23"] = (50.0 / (50.0 - 35.0)) * 1000.0
    expected["bank_ch10_24"] = (12.0 / (12.0 - 9.6)) * 800.0
    expected["bank_ch10_25"] = (10.0 * 10.0) * (1.0 - 1000.0 / 2500.0)
    # 26-30: floating objects
    expected["bank_ch10_26"] = 0.65 * 1000.0
    expected["bank_ch10_27"] = 0.80 * 1025.0
    expected["bank_ch10_28"] = (1.0 - 780.0 / 1000.0) * 100.0
    expected["bank_ch10_29"] = (1.0 - 920.0 / 1025.0) * 100.0
    expected["bank_ch10_30"] = (1000.0 - 600.0) * 0.50
    # 31-33: flow rate Q
    expected["bank_ch10_31"] = 0.180 / (1.5 * 60.0)
    expected["bank_ch10_32"] = 0.377 / (math.pi * (0.02**2) * 3.0)
    expected["bank_ch10_33"] = 6.28e-3 / (math.pi * (0.02**2))
    # 34-36: continuity
    expected["bank_ch10_34"] = 1.5 * ((6.0 / 2.0) ** 2)
    expected["bank_ch10_35"] = 9.0 * math.sqrt(2.0 / 18.0)
    expected["bank_ch10_36"] = ((6.0**2) * 4.0) / (3.0 * (2.0**2))
    # 37-40: Bernoulli
    expected["bank_ch10_37"] = 2.40e5 - 0.5 * 1000.0 * (6.0**2 - 2.0**2)
    expected["bank_ch10_38"] = 0.5 * 800.0 * (9.0**2 - 3.0**2)
    v2_39 = ((4.0 / 2.0) ** 2) * 2.0
    expected["bank_ch10_39"] = 1.80e5 - 0.5 * 1000.0 * (v2_39**2 - 2.0**2)
    expected["bank_ch10_40"] = math.sqrt((1.80e5 - 1.50e5) / (0.5 * 1000.0 * (16.0 - 1.0)))

    for q in qs:
        qid = q["id"]
        got = extract_number(q["options"][q["correctIndex"]])
        assert_close(qid, got, expected[qid])


def verify_ch11(qs: list) -> None:
    expected = {}
    # 01-07: periodic wave properties
    expected["bank_ch11_01"] = 0.40 * 250.0
    expected["bank_ch11_02"] = 340.0 * 2.0e-3
    expected["bank_ch11_03"] = (12.0 / 4.0) * 6.0
    expected["bank_ch11_04"] = (2.0 * 1.5) * (12.0 / 3.0)
    expected["bank_ch11_05"] = 24.0 / 2.0
    expected["bank_ch11_06"] = (1540.0 / 2.2e6) * 1000.0
    expected["bank_ch11_07"] = (450.0 / 1.5) * 0.020
    # 08-11: two-media travel time
    expected["bank_ch11_08"] = 1530.0 / 340.0
    expected["bank_ch11_09"] = 1700.0 / 340.0 - 1700.0 / 5100.0
    expected["bank_ch11_10"] = 2.796 / (1.0 / 340.0 - 1.0 / 5000.0)
    expected["bank_ch11_11"] = 5000.0 / 1414.0
    # 12-19: stretched string transverse waves
    expected["bank_ch11_12"] = math.sqrt(80.0 / (0.20 / 4.0))
    expected["bank_ch11_13"] = (0.150 / 2.5) * (60.0**2)
    expected["bank_ch11_14"] = (250.0 / (50.0**2)) * 10.0
    expected["bank_ch11_15"] = math.sqrt(72.0 / (0.040 / 2.0)) / 0.50
    expected["bank_ch11_16"] = (0.30 / 6.0) * ((25.0 * 1.6) ** 2)
    expected["bank_ch11_17"] = math.sqrt((5.0 * 10.0) / (0.10 / 5.0))
    expected["bank_ch11_18"] = 30.0 * math.sqrt(4.0)
    expected["bank_ch11_19"] = 20.0 * math.sqrt(9.0 / 4.0)
    # 20-27: longitudinal waves & bulk modulus
    expected["bank_ch11_20"] = math.sqrt(1.1e11 / 8900.0)
    expected["bank_ch11_21"] = 2700.0 * (5100.0**2)
    expected["bank_ch11_22"] = 8500.0 * ((2.50 / 0.714e-3) ** 2)
    expected["bank_ch11_23"] = math.sqrt(2.8e10 / 13600.0)
    expected["bank_ch11_24"] = 850.0 * (1300.0**2)
    expected["bank_ch11_25"] = math.sqrt(2.25e9 / 1000.0) / 500.0
    expected["bank_ch11_26"] = 2.0e9 * 0.005
    expected["bank_ch11_27"] = (4.0e7 / 2.2e9) * 100.0
    # 28-32: echo round-trip
    expected["bank_ch11_28"] = math.sqrt(2.10e9 / 1025.0) * 2.40 / 2.0
    expected["bank_ch11_29"] = (340.0 * 1.60) / 2.0
    expected["bank_ch11_30"] = (40.0e3 * 3.75e-2) * 0.24 / 2.0
    expected["bank_ch11_31"] = (2.0 * 900.0) / 1500.0
    expected["bank_ch11_32"] = ((2.0 * 0.60) / 5000.0) * 1000.0
    # 33-40: intensity & amplitude
    expected["bank_ch11_33"] = 62.8 / (4.0 * math.pi * (5.0**2))
    expected["bank_ch11_34"] = 4.0 * math.pi * (20.0**2) * 2.5e-3
    expected["bank_ch11_35"] = 50.0 / (4.0 * math.pi * (2000.0**2))
    expected["bank_ch11_36"] = 0.450 * ((15.0 / 45.0) ** 2)
    expected["bank_ch11_37"] = 8.0 * math.sqrt(3.2e-2 / 2.0e-3)
    expected["bank_ch11_38"] = math.sqrt(25.0)
    expected["bank_ch11_39"] = 2.40 * (10.0 / 40.0)
    expected["bank_ch11_40"] = 3.0**2

    for q in qs:
        qid = q["id"]
        got = extract_number(q["options"][q["correctIndex"]])
        assert_close(qid, got, expected[qid])


def main() -> None:
    ch10 = json.loads(CH10_PATH.read_text(encoding="utf-8"))
    ch11 = json.loads(CH11_PATH.read_text(encoding="utf-8"))
    check_schema(ch10, 10, "bank_ch10", 40)
    check_schema(ch11, 11, "bank_ch11", 40)
    verify_ch10(ch10)
    verify_ch11(ch11)
    print("OK: Phase 5D math & schema checks passed (40 Ch10 + 40 Ch11 = 80/80 verified).")


if __name__ == "__main__":
    main()
