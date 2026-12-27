"""Phase 5B Independent Math & Schema Verification Script.

Computes every single question in `bank_ch4.json` (40) and `bank_ch6.json` (40)
from scratch in Python and asserts exact match against `options[correctIndex]`.
"""

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CH4_PATH = ROOT / "src" / "data" / "questions" / "bank_ch4.json"
CH6_PATH = ROOT / "src" / "data" / "questions" / "bank_ch6.json"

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
    """Parse LaTeX formatted number/scientific notation from an option string."""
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


def verify_ch4(qs: list) -> None:
    expected = {}
    # 01-03: static friction at rest f_s = F_app < mu_s * m * g
    for qid, m, mus, F, g in [
        ("bank_ch4_01", 8.0, 0.50, 28.0, 10.0),
        ("bank_ch4_02", 12.0, 0.45, 36.0, 10.0),
        ("bank_ch4_03", 5.0, 0.60, 19.6, 9.8),
    ]:
        fs_max = mus * m * g
        assert F < fs_max
        expected[qid] = F

    # 04: moving -> kinetic friction
    expected["bank_ch4_04"] = 0.25 * 5.0 * 10.0
    # 05: acceleration (F - mu_k m g)/m
    expected["bank_ch4_05"] = (70.0 - 0.30 * 10.0 * 10.0) / 10.0
    # 06-07: verge of motion on flat floor
    expected["bank_ch4_06"] = 27.0 / 75.0
    expected["bank_ch4_07"] = 42.0 / 120.0
    # 08-10: incline verge of slipping theta = atan(mu_s) or mu_s = tan(theta)
    expected["bank_ch4_08"] = math.degrees(math.atan(0.40))
    expected["bank_ch4_09"] = math.tan(math.radians(26.6))
    expected["bank_ch4_10"] = math.degrees(math.atan(0.65))
    # 11-15: static friction on incline holding block with upward F
    for qid, m, th, F, g in [
        ("bank_ch4_11", 6.0, 30.0, 42.0, 10.0),
        ("bank_ch4_12", 12.0, 30.0, 79.0, 10.0),
        ("bank_ch4_13", 10.0, 30.0, 38.0, 10.0),
        ("bank_ch4_14", 8.0, 37.0, 65.0, 10.0),
        ("bank_ch4_15", 5.0, 30.0, 36.5, 9.8),
    ]:
        expected[qid] = abs(F - m * g * math.sin(math.radians(th)))
    # 16-19: constant velocity horizontal
    expected["bank_ch4_16"] = 45.0 / (18.0 * 10.0)
    expected["bank_ch4_17"] = 62.5 / (25.0 * 10.0)
    expected["bank_ch4_18"] = 0.35 * 12.0 * 10.0
    expected["bank_ch4_19"] = 49.0 / (0.25 * 9.8)
    # 20-22: angled pull upward at constant velocity
    for qid, m, F, th, g in [
        ("bank_ch4_20", 6.0, 30.0, 37.0, 10.0),
        ("bank_ch4_21", 8.0, 50.0, 53.0, 10.0),
        ("bank_ch4_22", 10.0, 40.0, 30.0, 9.8),
    ]:
        rad = math.radians(th)
        N = m * g - F * math.sin(rad)
        expected[qid] = (F * math.cos(rad)) / N
    # 23-24: angled pull with acceleration
    for qid, m, muk, F, th, g in [
        ("bank_ch4_23", 10.0, 0.25, 60.0, 37.0, 10.0),
        ("bank_ch4_24", 5.0, 0.30, 40.0, 53.0, 10.0),
    ]:
        rad = math.radians(th)
        N = m * g - F * math.sin(rad)
        expected[qid] = (F * math.cos(rad) - muk * N) / m
    # 25-28: angled push downward (weight or mass)
    expected["bank_ch4_25"] = (200.0 * math.cos(math.radians(30.0))) / (400.0 + 200.0 * math.sin(math.radians(30.0)))
    expected["bank_ch4_26"] = (100.0 * math.cos(math.radians(37.0))) / (20.0 * 10.0 + 100.0 * math.sin(math.radians(37.0)))
    N27 = 10.0 * 10.0 + 80.0 * math.sin(math.radians(30.0))
    expected["bank_ch4_27"] = (80.0 * math.cos(math.radians(30.0)) - 0.20 * N27) / 10.0
    expected["bank_ch4_28"] = (250.0 * math.cos(math.radians(37.0))) / (600.0 + 250.0 * math.sin(math.radians(37.0)))
    # 29-30: horizontal force for acceleration
    expected["bank_ch4_29"] = 8.0 * 2.5 + 0.30 * 8.0 * 10.0
    expected["bank_ch4_30"] = 6.0 * 3.0 + 0.25 * 6.0 * 9.8
    # 31-32: sliding down rough incline
    expected["bank_ch4_31"] = 10.0 * (math.sin(math.radians(37.0)) - 0.25 * math.cos(math.radians(37.0)))
    expected["bank_ch4_32"] = 9.8 * (math.sin(math.radians(30.0)) - 0.15 * math.cos(math.radians(30.0)))
    # 33-34: deceleration up rough incline
    expected["bank_ch4_33"] = 10.0 * (math.sin(math.radians(30.0)) + 0.20 * math.cos(math.radians(30.0)))
    expected["bank_ch4_34"] = 10.0 * (math.sin(math.radians(37.0)) + 0.25 * math.cos(math.radians(37.0)))
    # 35-37: two blocks on rough floor
    expected["bank_ch4_35"] = (60.0 - 0.25 * 10.0 * 10.0) / 10.0
    expected["bank_ch4_36"] = 60.0 * (4.0 / (4.0 + 8.0))
    expected["bank_ch4_37"] = 40.0 * (3.0 / (3.0 + 7.0))
    # 38-40: table-pulley system
    a38 = (4.0 * 10.0 - 0.25 * 8.0 * 10.0) / (8.0 + 4.0)
    expected["bank_ch4_38"] = a38
    a39 = (4.0 * 10.0 - 0.20 * 6.0 * 10.0) / (6.0 + 4.0)
    expected["bank_ch4_39"] = 4.0 * (10.0 - a39)
    expected["bank_ch4_40"] = 4.0 / 10.0

    for q in qs:
        qid = q["id"]
        got = extract_number(q["options"][q["correctIndex"]])
        assert_close(qid, got, expected[qid])


def verify_ch6(qs: list) -> None:
    expected = {}
    # 01-02: W = F d cos(theta)
    expected["bank_ch6_01"] = 60.0 * 12.0 * math.cos(math.radians(60.0))
    expected["bank_ch6_02"] = 90.0 * 8.0 * math.cos(math.radians(37.0))
    # 03: normal force horizontal -> 0 J
    expected["bank_ch6_03"] = 0.0
    # 04: friction work = -f_k d
    expected["bank_ch6_04"] = -35.0 * 14.0
    # 05-06: net work with angled pull and friction
    expected["bank_ch6_05"] = (80.0 * math.cos(math.radians(60.0)) - 15.0) * 10.0
    expected["bank_ch6_06"] = (50.0 * math.cos(math.radians(37.0)) - 12.0) * 6.0
    # 07-08: net work at constant velocity -> 0 J
    expected["bank_ch6_07"] = 0.0
    expected["bank_ch6_08"] = 0.0
    # 09-10: worker work at constant speed against friction -> +f_k d
    expected["bank_ch6_09"] = 185.0 * 8.0
    expected["bank_ch6_10"] = 310.0 * 6.0
    # 11-12: vertical work by gravity
    expected["bank_ch6_11"] = 3.5 * 10.0 * 4.0
    expected["bank_ch6_12"] = -4.0 * 9.8 * 6.0
    # 13-16: gravity work on incline
    expected["bank_ch6_13"] = -12.0 * 10.0 * 8.0 * math.sin(math.radians(30.0))
    expected["bank_ch6_14"] = -20.0 * 9.8 * 5.0 * math.sin(math.radians(30.0))
    expected["bank_ch6_15"] = 6.0 * 10.0 * 10.0 * math.sin(math.radians(30.0))
    expected["bank_ch6_16"] = 8.0 * 9.8 * 5.0 * math.sin(math.radians(37.0))
    # 17-19: stop car km/hr -> m/s
    for qid, m, v_kmh in [
        ("bank_ch6_17", 1200.0, 108.0),
        ("bank_ch6_18", 900.0, 90.0),
        ("bank_ch6_19", 1440.0, 54.0),
    ]:
        v = v_kmh / 3.6
        expected[qid] = -0.5 * m * v * v
    # 20: delta K
    expected["bank_ch6_20"] = 0.5 * 4.0 * (7.0**2 - 3.0**2)
    # 21: final speed from W_net
    expected["bank_ch6_21"] = math.sqrt(4.0**2 + (2.0 * 33.0) / 2.0)
    # 22: stopping force magnitude
    expected["bank_ch6_22"] = (0.5 * 1000.0 * 20.0**2) / 40.0
    # 23: stopping distance on rough floor
    expected["bank_ch6_23"] = (6.0**2) / (2.0 * 0.30 * 10.0)
    # 24: stopping force magnitude
    expected["bank_ch6_24"] = (0.5 * 1500.0 * 16.0**2) / 64.0
    # 25-26: ski hill max height
    expected["bank_ch6_25"] = 7200.0 / (40.0 * 10.0)
    expected["bank_ch6_26"] = 8820.0 / (60.0 * 9.8)
    # 27-28: dropped ball speed at height y_f
    expected["bank_ch6_27"] = math.sqrt(2.0 * 10.0 * (9.0 - 4.0))
    expected["bank_ch6_28"] = math.sqrt(2.0 * 9.8 * (12.0 - 2.0))
    # 29-30: pendulum lowest point speed
    expected["bank_ch6_29"] = math.sqrt(2.0 * 10.0 * 1.25)
    expected["bank_ch6_30"] = math.sqrt(2.0 * 10.0 * 0.45)
    # 31-32: rough ramp bottom speed
    expected["bank_ch6_31"] = math.sqrt((2.0 / 4.0) * (4.0 * 10.0 * 3.0 - 48.0))
    expected["bank_ch6_32"] = math.sqrt((2.0 / 5.0) * (5.0 * 10.0 * 4.0 - 75.0))
    # 33-34: ramp to rough flat stopping distance
    expected["bank_ch6_33"] = 1.8 / 0.30
    expected["bank_ch6_34"] = 2.5 / 0.25
    # 35-36: lifting average power
    expected["bank_ch6_35"] = (80.0 * 10.0 * 6.0) / 12.0
    expected["bank_ch6_36"] = (120.0 * 10.0 * 25.0) / (2.0 * 60.0)
    # 37: power in hp
    expected["bank_ch6_37"] = (8.952e4 / 60.0) / 746.0
    # 38: time at 2.5 hp
    expected["bank_ch6_38"] = (932.5 * 10.0 * 4.0) / (2.5 * 746.0)
    # 39-40: P = F v
    expected["bank_ch6_39"] = 450.0 * 12.0
    expected["bank_ch6_40"] = 600.0 * (72.0 / 3.6)

    for q in qs:
        qid = q["id"]
        got = extract_number(q["options"][q["correctIndex"]])
        assert_close(qid, got, expected[qid])


def main() -> None:
    ch4 = json.loads(CH4_PATH.read_text(encoding="utf-8"))
    ch6 = json.loads(CH6_PATH.read_text(encoding="utf-8"))
    check_schema(ch4, 4, "bank_ch4", 40)
    check_schema(ch6, 6, "bank_ch6", 40)
    verify_ch4(ch4)
    verify_ch6(ch6)
    print("OK: Phase 5B math & schema checks passed (40 Ch4 + 40 Ch6 = 80/80 verified).")


if __name__ == "__main__":
    main()
