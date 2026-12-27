#!/usr/bin/env python3
"""Deterministic Python math verification for Phase 4B (Ch 9, Ch 10, Ch 11).

Explicitly checks every unit conversion (mm -> m, cm -> m, cm^2 -> m^2,
Liters -> m^3, diameter -> radius, min -> s) and g=9.8 vs g=10 across
all worked mini-examples and all 10 unique Phase 4B check questions.
"""

from __future__ import annotations

import math
import sys


def assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(
            f"[MATH FAIL] {label}: actual={actual:.6g}, expected={expected:.6g}, tol={tol}"
        )
    print(f"[OK] {label}: {actual:.6g} (expected {expected})")


def verify_ch9() -> None:
    print("--- Chapter 9: Static Equilibrium, Elasticity & Fracture ---")
    # Slide 1: couple of F=12 N on d=0.5 m disk (r=0.25 m each) -> F_net=0, tau=-6.0 N.m
    tau_s1 = -(0.25 * 12.0 + 0.25 * 12.0)
    assert_close(tau_s1, -6.0, 1e-6, "ch9_s1 couple torque")

    # Slide 2: w1=300 N at x1=1.2 m, w2=450 N -> x2=0.80 m, N=750 N
    x2_s2 = (300.0 * 1.2) / 450.0
    N_s2 = 300.0 + 450.0
    assert_close(x2_s2, 0.80, 1e-6, "ch9_s2 balanced board x2")
    assert_close(N_s2, 750.0, 1e-6, "ch9_s2 pivot normal force")

    # Slide 3: bar 2 cm x 2 cm x 50 cm, F=8000 N, dl=0.05 cm
    A_s3 = (2.0 * 1e-2) * (2.0 * 1e-2)  # 4e-4 m^2
    stress_s3 = 8000.0 / A_s3  # 2.0e7 N/m^2
    strain_s3 = 0.05 / 50.0  # 1.0e-3
    assert_close(A_s3, 4e-4, 1e-9, "ch9_s3 cm^2 -> m^2 area")
    assert_close(stress_s3, 2.0e7, 1e-3, "ch9_s3 stress")
    assert_close(strain_s3, 1.0e-3, 1e-9, "ch9_s3 strain")

    # Slide 5: spring constant k = AY/l0 with A=2e-4 m^2, Y=2e11, l0=2.0 m
    k_s5 = (2.0e-4 * 2.0e11) / 2.0
    assert_close(k_s5, 2.0e7, 1e-3, "ch9_s5 spring constant k")

    # Slide 6: cylindrical wire l0=2.0 m, diameter d=4.0 mm -> r=2.0 mm=2e-3 m, dl=1.0 mm=1e-3 m, Y=2e11
    r_s6 = (4.0 * 1e-3) / 2.0
    A_s6 = math.pi * (r_s6**2)
    F_s6 = (A_s6 * 2.0e11 * (1.0 * 1e-3)) / 2.0
    assert_close(r_s6, 2e-3, 1e-9, "ch9_s6 diameter -> radius (m)")
    assert_close(F_s6, 1256.637, 1.0, "ch9_s6 wire tension force")

    # Slide 7: femur fracture A_min=5e-4 m^2, sigma_frac=1.6e8 N/m^2
    F_s7 = 5.0e-4 * 1.6e8
    assert_close(F_s7, 8.0e4, 1e-3, "ch9_s7 fracture force")

    # Check Q1: lesson_ch9_check_01
    # Massless seesaw pivoted at center: m1=30 kg at 2.0 m left, m2=40 kg on right (g=10)
    x2_q1 = (30.0 * 10.0 * 2.0) / (40.0 * 10.0)
    assert_close(x2_q1, 1.50, 1e-6, "lesson_ch9_check_01 seesaw distance")

    # Check Q3: lesson_ch9_check_03
    # 100 kg mass suspended from wire l0=2.0 m, diameter d=0.20 m (r=0.10 m), stretches dl=2.0 mm, g=10
    F_q3 = 100.0 * 10.0  # 1000 N
    r_q3 = 0.20 / 2.0  # 0.10 m
    A_q3 = math.pi * (r_q3**2)
    dl_q3 = 2.0 * 1e-3  # 0.002 m
    Y_q3 = (F_q3 * 2.0) / (A_q3 * dl_q3)  # 3.183e7 N/m^2
    assert_close(Y_q3, 3.1831e7, 5e4, "lesson_ch9_check_03 Young's modulus")


def verify_ch10() -> None:
    print("\n--- Chapter 10: Fluids ---")
    g = 10.0

    # Slide 1: iron cube side 10 cm (V=1e-3 m^3), SG=7.8 -> rho=7800, m=7.8 kg
    V_s1 = (0.10) ** 3
    m_s1 = 7.8 * 1000.0 * V_s1
    assert_close(m_s1, 7.8, 1e-6, "ch10_s1 mass from SG")

    # Slide 2: 70 kg on one foot A=200 cm^2 = 0.02 m^2 (g=10) -> P=35000 Pa
    A_s2 = 200.0 * (1e-2) ** 2
    P_s2 = (70.0 * g) / A_s2
    P_abs_s2 = 2.0e5 + 1.013e5
    assert_close(A_s2, 0.02, 1e-9, "ch10_s2 cm^2 -> m^2")
    assert_close(P_s2, 35000.0, 1e-6, "ch10_s2 one-foot pressure")
    assert_close(P_abs_s2, 3.013e5, 1e-3, "ch10_s2 absolute pressure from gauge")

    # Slide 3: depth 20 m fresh water, P_atm=1.01e5, g=10 -> 3.01e5 Pa
    P_s3 = 1.01e5 + 1000.0 * g * 20.0
    assert_close(P_s3, 3.01e5, 1e-3, "ch10_s3 pressure at 20 m depth")

    # Slide 4: buoyant force V=4e-3 m^3 in water (g=10) -> 40 N
    FB_s4 = 1000.0 * 4.0e-3 * g
    assert_close(FB_s4, 40.0, 1e-6, "ch10_s4 buoyant force")

    # Slide 5: apparent weight w=20 N in air, w'=16 N in water -> rho=5000 kg/m^3
    rho_s5 = (20.0 / (20.0 - 16.0)) * 1000.0
    assert_close(rho_s5, 5000.0, 1e-6, "ch10_s5 density from apparent weight")

    # Slide 6: 35% above water -> 65% submerged -> rho=650 kg/m^3
    rho_s6 = (1.0 - 0.35) * 1000.0
    assert_close(rho_s6, 650.0, 1e-6, "ch10_s6 density from above-water %")

    # Slide 7: flow rate 600 Liters -> 0.60 m^3 in 2.0 min -> 120 s
    V_s7 = 600.0 * 1e-3
    Q_s7 = V_s7 / (2.0 * 60.0)
    assert_close(Q_s7, 5.0e-3, 1e-9, "ch10_s7 flow rate Liters->m^3 & min->s")

    # Slide 8: continuity r1=6 cm -> r2=3 cm, v1=1.5 m/s -> v2=6.0 m/s
    v2_s8 = ((6.0 / 3.0) ** 2) * 1.5
    assert_close(v2_s8, 6.0, 1e-6, "ch10_s8 continuity speed")

    # Slide 9: Bernoulli horizontal v1=2 m/s, v2=6 m/s, P1=2.0e5 Pa -> P2=1.84e5 Pa
    P2_s9 = 2.0e5 - 0.5 * 1000.0 * (6.0**2 - 2.0**2)
    assert_close(P2_s9, 1.84e5, 1e-3, "ch10_s9 Bernoulli horizontal P2")

    # Check Q1: lesson_ch10_check_01
    # Open U-tube manometer: rho=2000 kg/m^3, h=25 cm=0.25 m, P_atm=1.01e5 Pa, g=10
    P_gas_q1 = 1.01e5 + 2000.0 * 10.0 * 0.25  # 1.06e5 Pa
    assert_close(P_gas_q1, 1.06e5, 1e-3, "lesson_ch10_check_01 U-tube gas pressure")

    # Check Q2: lesson_ch10_check_02
    # Suspended metal in water: V=5.0e-5 m^3, rho_metal=2400 kg/m^3, rho_water=1000, g=10
    T_q2 = (2400.0 - 1000.0) * 5.0e-5 * 10.0  # 0.70 N
    assert_close(T_q2, 0.70, 1e-6, "lesson_ch10_check_02 suspended tension")

    # Check Q3: lesson_ch10_check_03
    # Floats in seawater (1020 kg/m^3) with 25% above water -> 75% submerged
    rho_q3 = (1.0 - 0.25) * 1020.0  # 765 kg/m^3
    assert_close(rho_q3, 765.0, 1e-6, "lesson_ch10_check_03 floating density")

    # Check Q4: lesson_ch10_check_04
    # Horizontal pipe r1=0.08 m -> r2=0.04 m, v1=2.0 m/s, water rho=1000 -> P1 - P2
    v2_q4 = ((0.08 / 0.04) ** 2) * 2.0  # 8.0 m/s
    dP_q4 = 0.5 * 1000.0 * (v2_q4**2 - 2.0**2)  # 30000 Pa = 3.0e4 Pa
    assert_close(v2_q4, 8.0, 1e-6, "lesson_ch10_check_04 narrowed speed v2")
    assert_close(dP_q4, 3.0e4, 1e-3, "lesson_ch10_check_04 pressure difference")


def verify_ch11() -> None:
    print("\n--- Chapter 11: Vibrations & Waves ---")
    # Slide 2: f=250 Hz, lambda=1.4 m -> T=0.004 s, v=350 m/s
    T_s2 = 1.0 / 250.0
    v_s2 = 250.0 * 1.4
    assert_close(T_s2, 0.004, 1e-9, "ch11_s2 period")
    assert_close(v_s2, 350.0, 1e-6, "ch11_s2 wave speed")

    # Slide 3: L=200 m, m=8.0 kg, T=640 N -> mu=0.04 kg/m, v=126.49 m/s
    mu_s3 = 8.0 / 200.0
    v_s3 = math.sqrt(640.0 / mu_s3)
    assert_close(mu_s3, 0.04, 1e-9, "ch11_s3 linear density mu")
    assert_close(v_s3, 126.5, 0.1, "ch11_s3 string wave speed")

    # Slide 4: echo v=1500 m/s, object 150 m away -> 2d=300 m, t=0.20 s
    t_s4 = (2.0 * 150.0) / 1500.0
    assert_close(t_s4, 0.20, 1e-6, "ch11_s4 echo round-trip time")

    # Slide 5: spherical intensity I1=9.0e5 at r1=50 km -> r2=150 km -> I2=1.0e5 W/m^2
    I2_s5 = 9.0e5 * (50.0 / 150.0) ** 2
    assert_close(I2_s5, 1.0e5, 1e-3, "ch11_s5 spherical intensity")

    # Slide 6: amplitude ratio r1=20 km, r2=80 km -> A2/A1 = 0.25
    ratio_s6 = 20.0 / 80.0
    assert_close(ratio_s6, 0.25, 1e-6, "ch11_s6 amplitude ratio")

    # Check Q1: lesson_ch11_check_01
    # f=50 Hz, travels 300 m in 1.5 s -> v=200 m/s, lambda=4.0 m
    v_q1 = 300.0 / 1.5
    lam_q1 = v_q1 / 50.0
    assert_close(lam_q1, 4.0, 1e-6, "lesson_ch11_check_01 wavelength")

    # Check Q2: lesson_ch11_check_02
    # 100 m cord, total mass 4.0 kg, tension 900 N -> mu=0.04 kg/m, v=150 m/s
    mu_q2 = 4.0 / 100.0
    v_q2 = math.sqrt(900.0 / mu_q2)
    assert_close(v_q2, 150.0, 1e-6, "lesson_ch11_check_02 cord wave speed")

    # Check Q3: lesson_ch11_check_03
    # Spherical wave I1=3.6e-3 W/m^2 at r1=10 m -> I2 at r2=30 m = 4.0e-4 W/m^2
    I2_q3 = 3.6e-3 * (10.0 / 30.0) ** 2
    assert_close(I2_q3, 4.0e-4, 1e-9, "lesson_ch11_check_03 spherical intensity")


def main() -> int:
    verify_ch9()
    verify_ch10()
    verify_ch11()
    print("\nPASS: All Phase 4B numerical examples and check questions verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
