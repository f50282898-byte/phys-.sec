#!/usr/bin/env python3
"""Deterministic Python math verification for Phase 4A (Ch 4, Ch 6, Ch 8).

Verifies every single numerical worked mini-example and every numerical
in-lesson check question (lesson_ch4_check_01..03, lesson_ch6_check_01..04,
lesson_ch8_check_01..03) before values are written to JSON.
"""

from __future__ import annotations

import math
import sys


def assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(
            f"[MATH FAIL] {label}: actual={actual:.6f}, expected={expected:.6f}, tol={tol}"
        )
    print(f"[OK] {label}: {actual:.4f} (expected {expected})")


def verify_ch4() -> None:
    print("--- Chapter 4: Friction & Inclines ---")
    # Slide 1 worked example: w=40 N, F1=12 N (at rest), F2=24 N (starts sliding)
    w = 40.0
    f_s_rest = 12.0
    mu_s = 24.0 / w
    assert_close(f_s_rest, 12.0, 1e-6, "ch4_s1 static friction at rest")
    assert_close(mu_s, 0.60, 1e-6, "ch4_s1 coefficient of static friction")

    # Slide 2 worked example: m=5 kg, F=30 N, mu_k=0.2, g=10
    g = 10.0
    m = 5.0
    f_k = 0.2 * m * g
    a = (30.0 - f_k) / m
    assert_close(f_k, 10.0, 1e-6, "ch4_s2 kinetic friction")
    assert_close(a, 4.0, 1e-6, "ch4_s2 acceleration")

    # Slide 3 worked example: pull m=5 kg at constant velocity, F=25 N, theta=37 deg, g=10
    rad37 = math.radians(37.0)
    N_pull = m * g - 25.0 * math.sin(rad37)
    mu_k_pull = (25.0 * math.cos(rad37)) / N_pull
    assert_close(N_pull, 34.9546, 0.05, "ch4_s3 normal force pulling up")
    assert_close(mu_k_pull, 0.57, 0.01, "ch4_s3 mu_k pulling up")

    # Slide 4 worked example: push 500 N crate at constant velocity, F=200 N, theta=30 deg below horiz
    rad30 = math.radians(30.0)
    N_push = 500.0 + 200.0 * math.sin(rad30)
    f_k_push = 200.0 * math.cos(rad30)
    mu_k_push = f_k_push / N_push
    assert_close(N_push, 600.0, 1e-6, "ch4_s4 normal force pushing down")
    assert_close(f_k_push, 173.205, 0.05, "ch4_s4 horizontal component")
    assert_close(mu_k_push, 0.2887, 0.005, "ch4_s4 mu_k pushing down")

    # Slide 5 worked example: critical angle mu_s = 0.58
    theta_crit = math.degrees(math.atan(0.58))
    assert_close(theta_crit, 30.1, 0.1, "ch4_s5 critical angle")

    # Slide 6 worked example: sliding down rough incline theta=30 deg, mu_k=0.20, g=10
    a_inc = g * (math.sin(rad30) - 0.20 * math.cos(rad30))
    assert_close(a_inc, 3.27, 0.01, "ch4_s6 acceleration down rough incline")

    # Slide 7 worked example: table-pulley m1=6 kg (mu_k=0.25), m2=4 kg hanging, g=10
    m1, m2 = 6.0, 4.0
    f1k = 0.25 * m1 * g
    a_sys = (m2 * g - f1k) / (m1 + m2)
    T_sys = m2 * (g - a_sys)
    assert_close(a_sys, 2.5, 1e-6, "ch4_s7 pulley system acceleration")
    assert_close(T_sys, 30.0, 1e-6, "ch4_s7 pulley rope tension")

    # Check Q1: lesson_ch4_check_01
    # 6.0 kg block at rest, mu_s=0.50, mu_k=0.30, horizontal F=20 N, g=10 m/s^2
    f_s_max_q1 = 0.50 * 6.0 * 10.0  # 30.0 N
    f_applied_q1 = 20.0
    assert f_applied_q1 < f_s_max_q1
    ans_q1 = f_applied_q1  # stays at rest => f_s = 20.0 N
    assert_close(ans_q1, 20.0, 1e-6, "lesson_ch4_check_01 static friction")

    # Check Q2: lesson_ch4_check_02
    # 8.0 kg block at rest on 30 deg incline, upward F=52 N along incline, g=10 m/s^2
    mg_sin_q2 = 8.0 * 10.0 * math.sin(math.radians(30.0))  # 40.0 N
    fs_q2 = 52.0 - mg_sin_q2  # 12.0 N down the incline
    assert_close(fs_q2, 12.0, 1e-6, "lesson_ch4_check_02 static friction on incline")

    # Check Q3: lesson_ch4_check_03
    # Two blocks on horizontal rough surface: m1=3.0 kg, m2=5.0 kg, F=40 N, mu_k=0.20, g=10 m/s^2
    f_tot_q3 = 0.20 * (3.0 + 5.0) * 10.0  # 16.0 N
    a_q3 = (40.0 - f_tot_q3) / (3.0 + 5.0)  # 3.0 m/s^2
    assert_close(a_q3, 3.0, 1e-6, "lesson_ch4_check_03 two-block acceleration")


def verify_ch6() -> None:
    print("\n--- Chapter 6: Work & Energy ---")
    g = 10.0

    # Slide 1 worked example: F=80 N at 60 deg, dx=15 m
    w1 = 80.0 * 15.0 * math.cos(math.radians(60.0))
    assert_close(w1, 600.0, 1e-6, "ch6_s1 work at 60 deg")

    # Slide 2 worked example: F=50 N, fk=18 N, dx=5 m
    w_net_s2 = (50.0 - 18.0) * 5.0
    assert_close(w_net_s2, 160.0, 1e-6, "ch6_s2 net work")

    # Slide 3 worked example: m=4 kg, yi=2 m, yf=7 m, g=10
    wg_s3 = -4.0 * g * (7.0 - 2.0)
    assert_close(wg_s3, -200.0, 1e-6, "ch6_s3 work done by gravity")

    # Slide 4 worked example: m=2 kg, vi=4 m/s, vf=10 m/s
    w_net_s4 = 0.5 * 2.0 * (10.0**2 - 4.0**2)
    assert_close(w_net_s4, 84.0, 1e-6, "ch6_s4 work-KE theorem")

    # Slide 5 worked example: m=2 kg, h=2.0 m, W_f=-15 J, g=10
    w_g_s5 = -2.0 * g * (0.0 - 2.0)  # +40 J
    w_tot_s5 = w_g_s5 + (-15.0)  # +25 J
    v_f_s5 = math.sqrt(2.0 * w_tot_s5 / 2.0)
    assert_close(v_f_s5, 5.0, 1e-6, "ch6_s5 final speed with friction")

    # Slide 6 worked example: dropped yi=6.0 m -> yf=1.0 m, g=10
    v_f_s6 = math.sqrt(2.0 * g * (6.0 - 1.0))
    assert_close(v_f_s6, 10.0, 1e-6, "ch6_s6 conservation of energy drop")

    # Slide 7 worked example: pendulum yi=0.80 m -> yf=0, g=10
    v_f_s7 = math.sqrt(2.0 * g * 0.80)
    assert_close(v_f_s7, 4.0, 1e-6, "ch6_s7 simple pendulum lowest speed")

    # Slide 8 worked example: m=70 kg, h=6.0 m, t=5.0 s, g=10
    w_s8 = 70.0 * g * 6.0
    p_w_s8 = w_s8 / 5.0
    p_hp_s8 = p_w_s8 / 746.0
    assert_close(p_w_s8, 840.0, 1e-6, "ch6_s8 power in watts")
    assert_close(p_hp_s8, 1.13, 0.01, "ch6_s8 power in horsepower")

    # Check Q1: lesson_ch6_check_01
    # 400 N box moved 12 m at constant velocity by 90 N horizontal force -> W_net = 0 J
    w_net_q1 = 0.0
    assert_close(w_net_q1, 0.0, 1e-6, "lesson_ch6_check_01 constant velocity net work")

    # Check Q2: lesson_ch6_check_02
    # 2.5 kg block pushed 6.0 m UP a 30 deg incline, g=10 m/s^2 -> W_g
    yf_q2 = 6.0 * math.sin(math.radians(30.0))  # 3.0 m
    wg_q2 = -2.5 * 10.0 * (yf_q2 - 0.0)  # -75.0 J
    assert_close(wg_q2, -75.0, 1e-6, "lesson_ch6_check_02 work by gravity up incline")

    # Check Q3: lesson_ch6_check_03
    # Net work to stop 800 kg car traveling at 72 km/h
    vi_q3 = 72.0 * 1000.0 / 3600.0  # 20.0 m/s
    w_q3 = 0.0 - 0.5 * 800.0 * (vi_q3**2)  # -160000 J = -1.60e5 J
    assert_close(w_q3, -160000.0, 1e-6, "lesson_ch6_check_03 stopping work")

    # Check Q4: lesson_ch6_check_04
    # Motor lifts 120 kg load vertically by 15 m at constant speed in 0.50 min, g=10 m/s^2
    t_q4 = 0.50 * 60.0  # 30 s
    w_q4 = 120.0 * 10.0 * 15.0  # 18000 J
    p_q4 = w_q4 / t_q4  # 600 W
    assert_close(p_q4, 600.0, 1e-6, "lesson_ch6_check_04 average power")


def verify_ch8() -> None:
    print("\n--- Chapter 8: Rotational Motion (Torque) ---")
    # Slide 2 worked example: r=1.5 m, F_perp=20 N
    t_s2 = 1.5 * 20.0
    assert_close(t_s2, 30.0, 1e-6, "ch8_s2 perpendicular torque")

    # Slide 3 worked example: r=3.0 m, F=40 N, theta=30 deg
    t_s3 = 3.0 * 40.0 * math.sin(math.radians(30.0))
    assert_close(t_s3, 60.0, 1e-6, "ch8_s3 angled torque")

    # Slide 4 worked example: r=2.0 m, F=15 N perpendicular CW
    t_s4 = -2.0 * 15.0
    assert_close(t_s4, -30.0, 1e-6, "ch8_s4 clockwise signed torque")

    # Slide 5 worked example: board pivoted at center, F1=10 N up at 3 m right (+30), F2=12 N down at 2 m right (-24)
    t_net_s5 = (3.0 * 10.0) - (2.0 * 12.0)
    assert_close(t_net_s5, 6.0, 1e-6, "ch8_s5 net torque on fulcrum board")

    # Slide 6 worked example: 4 m massless rod pivoted at left end
    # F1=20 N down perpendicular at 4 m (-80), F2=30 N upward at 2 m at 30 deg from vertical (+2*30*cos30)
    t_net_s6 = -(4.0 * 20.0) + (2.0 * 30.0 * math.cos(math.radians(30.0)))
    assert_close(t_net_s6, -28.04, 0.05, "ch8_s6 multi-force massless rod")

    # Check Q1: lesson_ch8_check_01 (conceptual zero-torque check: F at pivot or parallel to r -> tau=0)
    t_q1 = 0.0 * 60.0 * math.sin(math.radians(90.0))
    assert_close(t_q1, 0.0, 1e-6, "lesson_ch8_check_01 zero torque at pivot")

    # Check Q2: lesson_ch8_check_02
    # F=40 N at r=2.5 m from pivot, theta=30 deg, clockwise rotation -> -50.0 N.m
    t_q2 = -(2.5 * 40.0 * math.sin(math.radians(30.0)))
    assert_close(t_q2, -50.0, 1e-6, "lesson_ch8_check_02 signed torque CW")

    # Check Q3: lesson_ch8_check_03
    # 4.0 m massless rod pivoted at left end:
    # F1=15 N upward perpendicular at 2.0 m (+30.0 N.m)
    # F2=20 N downward at 4.0 m at 30 deg below horizontal (-4.0*20*sin30 = -40.0 N.m)
    t1_q3 = +2.0 * 15.0
    t2_q3 = -4.0 * 20.0 * math.sin(math.radians(30.0))
    t_net_q3 = t1_q3 + t2_q3
    assert_close(t_net_q3, -10.0, 1e-6, "lesson_ch8_check_03 net torque pivoted rod")


def main() -> int:
    verify_ch4()
    verify_ch6()
    verify_ch8()
    print("\nPASS: All Phase 4A numerical examples and check questions verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
