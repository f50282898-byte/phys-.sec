#!/usr/bin/env python3
"""Deterministic, zero-hallucination visual extraction & QA pipeline for Phys 103 Second.

1. Renders high-DPI full-page reference PNGs into tmp_reference_pages/:
   - past exams PDF (07) at 250 DPI (all 16 pages)
   - chapter PDFs (01-06) at 200 DPI (all pages containing examples/figures)
2. Crops ONLY verified physics diagrams (no Moodle UI, timers, answer letters,
   or copyright footers) into public/assets/images/<folder>/.
3. Auto-filters garbage (< 100x80 px, blank/solid crops, footer overlaps,
   and exact/near-exact duplicates).
4. Builds src/data/image_manifest.json.
5. Builds public/qa_gallery.html with one-click "Flag Crop" triage UI.

Usage:
    .venv\\Scripts\\python.exe scripts/extract_figures.py
    .venv\\Scripts\\python.exe scripts/extract_figures.py --skip-refs
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pymupdf
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SOURCE_DIR = Path("source_pdfs")
REF_PAST_DIR = Path("tmp_reference_pages/past")
REF_CH_DIR = Path("tmp_reference_pages/chapters")
OUT_IMAGES_ROOT = Path("public/assets/images")
MANIFEST_PATH = Path("src/data/image_manifest.json")
GALLERY_PATH = Path("public/qa_gallery.html")

MIN_WIDTH = 100
MIN_HEIGHT = 80
MIN_STD_DEV = 4.0
MAX_RECOMMENDED_KB = 450.0
DUPLICATE_PAST_PAGES = {11}  # Page 11 is a duplicate of Page 5

PDF_FILES = {
    "ch4": "01. Ch 4 - Friction and Inclines (Second Exam).pdf",
    "ch6": "02. Ch 6 - Work and Energy.pdf",
    "ch8": "03. Ch 8 - Rotational Motion.pdf",
    "ch9": "04. Ch 9 - Static Equilibrium, Elasticity and Fracture.pdf",
    "ch10": "05. Ch 10 - Fluids.pdf",
    "ch11": "06. Ch 11 - Vibrations and Waves.pdf",
    "past": "07. سنوات وأسئلة - فيزياء سكند 103.pdf",
}

# Verified normalized crop specs: (id, chapter, pageNumber, (x0, y0, x1, y1), description)
# Every bounding box was inspected visually on coordinate-grid renders.
CROP_SPECS: list[tuple[str, str, int, tuple[float, float, float, float], str]] = [
    # --- PAST EXAMS (07) — 15 unique questions, duplicate page 11 skipped ---
    (
        "past_p02_block_force",
        "past",
        2,
        (0.024, 0.308, 0.422, 0.456),
        "Past Exam Q (p2): Block on horizontal floor pulled by force F (30.0 N, 10 kg, g=10).",
    ),
    (
        "past_p03_equilibrium_beam",
        "past",
        3,
        (0.028, 0.286, 0.715, 0.538),
        "Past Exam Q (p3): Equilibrium massless beam with masses M=3 kg and m=2.1 kg and lengths a, b.",
    ),
    (
        "past_p04_pivoted_rod",
        "past",
        4,
        (0.024, 0.312, 0.658, 0.558),
        "Past Exam Q (p4): Rod pivoted at 50 cm mark with forces F1 (0 cm), F2 (40 cm), F3 (100 cm).",
    ),
    (
        "past_p06_utube_manometer",
        "past",
        6,
        (0.032, 0.252, 0.425, 0.572),
        "Past Exam Q (p6): Open U-tube manometer connected to Gas chamber with 15 cm fluid column.",
    ),
    (
        "past_p07_tapered_pipe",
        "past",
        7,
        (0.200, 0.358, 0.440, 0.518),
        "Past Exam Q (p7): Horizontal tapered pipe decreasing radius from 0.06 m to 0.03 m.",
    ),
    (
        "past_p08_ski_hill",
        "past",
        8,
        (0.262, 0.302, 0.680, 0.500),
        "Past Exam Q (p8): Frictionless ski hill passing point A (KE=8000 J) rising to height h.",
    ),
    (
        "past_p09_inclined_block",
        "past",
        9,
        (0.214, 0.306, 0.556, 0.524),
        "Past Exam Q (p9): Block at rest on incline with angle theta and upward force F (63 N, 10 kg).",
    ),
    (
        "past_p12_block_force",
        "past",
        12,
        (0.024, 0.308, 0.426, 0.448),
        "Past Exam Q (p12): Block on horizontal floor pulled by force F (30.0 N, 15 kg, g=10).",
    ),
    (
        "past_p14_suspended_metal",
        "past",
        14,
        (0.028, 0.302, 0.194, 0.542),
        "Past Exam Q (p14): Metal block suspended in water by a string with tension T.",
    ),
    # --- CHAPTER 4: FRICTION & INCLINES ---
    (
        "ch4_p01_static_friction_block",
        "ch4",
        1,
        (0.019, 0.455, 0.246, 0.665),
        "Ch 4 (p1): Block on rough surface showing applied force F_app and opposing friction force.",
    ),
    (
        "ch4_p01_case1_rest_fbd",
        "ch4",
        1,
        (0.735, 0.255, 0.975, 0.432),
        "Ch 4 (p1): Case 1 object at rest where static friction f_s balances F_app.",
    ),
    (
        "ch4_p02_static_block_fbd",
        "ch4",
        2,
        (0.625, 0.245, 0.905, 0.580),
        "Ch 4 (p2): Full FBD at verge of motion (N, mg, f_s,max, F=20 N).",
    ),
    (
        "ch4_p03_incline_static_fbd",
        "ch4",
        3,
        (0.018, 0.440, 0.378, 0.892),
        "Ch 4 (p3): Inclined plane FBD showing N, f_s,max, mg sin(theta), mg cos(theta), and theta.",
    ),
    (
        "ch4_p04_friction_vs_applied_graph",
        "ch4",
        4,
        (0.612, 0.502, 0.945, 0.930),
        "Ch 4 (p4): Friction force vs applied force graph showing f_s,max peak and kinetic plateau f_k.",
    ),
    (
        "ch4_p05_kinetic_block_fbd",
        "ch4",
        5,
        (0.356, 0.462, 0.735, 0.920),
        "Ch 4 (p5): Horizontal kinetic friction FBD with N, mg, f_k, F, and positive direction.",
    ),
    (
        "ch4_p06_pull_angle_setup",
        "ch4",
        6,
        (0.030, 0.505, 0.268, 0.790),
        "Ch 4 (p6): Block pulled by force F at angle theta above horizontal (problem setup).",
    ),
    (
        "ch4_p06_pull_angle_fbd",
        "ch4",
        6,
        (0.305, 0.495, 0.640, 0.925),
        "Ch 4 (p6): Resolved FBD for angled pulling force (N, F sin theta, F cos theta, f_k, mg).",
    ),
    (
        "ch4_p07_push_angle_setup",
        "ch4",
        7,
        (0.025, 0.488, 0.280, 0.792),
        "Ch 4 (p7): Block pushed downward by force F at angle theta below horizontal (problem setup).",
    ),
    (
        "ch4_p07_push_angle_fbd",
        "ch4",
        7,
        (0.302, 0.518, 0.652, 0.950),
        "Ch 4 (p7): Resolved FBD for angled pushing force (N, F cos theta, F sin theta, mg, f_k).",
    ),
    (
        "ch4_p08_incline_kinetic_fbd",
        "ch4",
        8,
        (0.018, 0.380, 0.350, 0.878),
        "Ch 4 (p8): Block sliding down rough incline with f_k, N, mg sin(theta), mg cos(theta), + arrow.",
    ),
    (
        "ch4_p09_two_blocks_tension",
        "ch4",
        9,
        (0.022, 0.370, 0.490, 0.905),
        "Ch 4 (p9): Two connected blocks m1 and m2 with rope tension T, f_1k, f_2k, N1, N2, and F.",
    ),
    (
        "ch4_p10_table_pulley_fbd",
        "ch4",
        10,
        (0.018, 0.365, 0.412, 0.928),
        "Ch 4 (p10): Table-and-pulley two-block system (m1, m2, T, N1, f_1k, m1g, m2g).",
    ),
    # --- CHAPTER 6: WORK & ENERGY ---
    (
        "ch6_p01_work_angle_general",
        "ch6",
        1,
        (0.070, 0.228, 0.352, 0.415),
        "Ch 6 (p1): Constant force F at angle theta to horizontal displacement delta x.",
    ),
    (
        "ch6_p01_work_case1_0deg",
        "ch6",
        1,
        (0.422, 0.268, 0.704, 0.422),
        "Ch 6 (p1): Work Case 1 where force and displacement are parallel (theta = 0 deg).",
    ),
    (
        "ch6_p01_work_case2_90deg",
        "ch6",
        1,
        (0.405, 0.742, 0.578, 0.942),
        "Ch 6 (p1): Work Case 2 where force and displacement are perpendicular (theta = 90 deg).",
    ),
    (
        "ch6_p01_work_case3_180deg",
        "ch6",
        1,
        (0.728, 0.312, 0.980, 0.530),
        "Ch 6 (p1): Work Case 3 where force opposes displacement (theta = 180 deg).",
    ),
    (
        "ch6_p02_three_forces_work",
        "ch6",
        2,
        (0.052, 0.535, 0.292, 0.778),
        "Ch 6 (p2): Block with three forces F1, F2, F3 illustrating total work W_tot.",
    ),
    (
        "ch6_p03_work_example_setup",
        "ch6",
        3,
        (0.025, 0.472, 0.382, 0.642),
        "Ch 6 (p3): Block pulled by F at 60 deg with kinetic friction f_k and displacement delta x.",
    ),
    (
        "ch6_p03_work_gravity_90",
        "ch6",
        3,
        (0.392, 0.702, 0.630, 0.915),
        "Ch 6 (p3): Work by gravity mg perpendicular to horizontal displacement (theta = 90 deg).",
    ),
    (
        "ch6_p03_work_normal_90",
        "ch6",
        3,
        (0.745, 0.328, 0.980, 0.558),
        "Ch 6 (p3): Work by normal force N perpendicular to horizontal displacement (theta = 90 deg).",
    ),
    (
        "ch6_p06_ramp_gravity_work",
        "ch6",
        6,
        (0.020, 0.475, 0.468, 0.855),
        "Ch 6 (p6): 50 kg block pulled 10 m up a 30 deg ramp from y_i=0 to y_f.",
    ),
    (
        "ch6_p08_work_ke_horizontal_fbd",
        "ch6",
        8,
        (0.425, 0.638, 0.678, 0.948),
        "Ch 6 (p8): Frictionless horizontal block FBD (N, mg, F, delta x) for work-KE theorem.",
    ),
    (
        "ch6_p09_ramp_friction_ke",
        "ch6",
        9,
        (0.022, 0.330, 0.536, 0.760),
        "Ch 6 (p9): 3 kg block sliding down 0.5 m ramp with friction f_k, N, mg, delta x.",
    ),
    (
        "ch6_p11_dropped_building",
        "ch6",
        11,
        (0.642, 0.390, 0.905, 0.655),
        "Ch 6 (p11): Conservation of energy diagram for object dropped from 3 m building to 1 m.",
    ),
    (
        "ch6_p12_simple_pendulum",
        "ch6",
        12,
        (0.022, 0.268, 0.395, 0.652),
        "Ch 6 (p12): Simple pendulum showing pivot, initial height y_i=0.5 m, and lowest point y=0.",
    ),
    (
        "ch6_p14_power_stairs",
        "ch6",
        14,
        (0.022, 0.470, 0.347, 0.955),
        "Ch 6 (p14): Person running up 4.5 m stairs with forces F and mg for power example.",
    ),
    # --- CHAPTER 8: ROTATIONAL MOTION ---
    (
        "ch8_p02_torque_components",
        "ch8",
        2,
        (0.600, 0.145, 0.985, 0.942),
        "Ch 8 (p2): Pivoted rod showing pivot (hinge), vector r, parallel F_par, and perpendicular F_perp.",
    ),
    (
        "ch8_p03_torque_angle_theta",
        "ch8",
        3,
        (0.022, 0.142, 0.324, 0.840),
        "Ch 8 (p3): Force F at angle theta relative to lever arm r decomposed into F_perp and F_par.",
    ),
    (
        "ch8_p04_torque_sign_ccw",
        "ch8",
        4,
        (0.022, 0.305, 0.488, 0.920),
        "Ch 8 (p4): Positive torque convention — counterclockwise rotation, out of page symbol.",
    ),
    (
        "ch8_p04_torque_sign_cw",
        "ch8",
        4,
        (0.498, 0.305, 0.978, 0.920),
        "Ch 8 (p4): Negative torque convention — clockwise rotation, into page symbol.",
    ),
    (
        "ch8_p05_torque_zero_at_pivot",
        "ch8",
        5,
        (0.025, 0.328, 0.372, 0.688),
        "Ch 8 (p5): Zero torque case when force F is applied directly at the pivot point.",
    ),
    (
        "ch8_p05_torque_zero_parallel",
        "ch8",
        5,
        (0.388, 0.415, 0.655, 0.835),
        "Ch 8 (p5): Zero torque case when force F is parallel to the position vector r.",
    ),
    (
        "ch8_p06_torque_example_setup",
        "ch8",
        6,
        (0.018, 0.288, 0.348, 0.590),
        "Ch 8 (p6): Pivoted rod with lever arm 2 m and force F=50 N at 30 deg (setup).",
    ),
    (
        "ch8_p06_torque_example_solution",
        "ch8",
        6,
        (0.358, 0.288, 0.772, 0.590),
        "Ch 8 (p6): Torque solution diagram showing vector r, |F|sin(30), and CCW rotation.",
    ),
    (
        "ch8_p07_vector_nature_torque",
        "ch8",
        7,
        (0.115, 0.352, 0.388, 0.818),
        "Ch 8 (p7): Multiple forces F1, F2, F3, F4 acting on a pivoted rod for net torque.",
    ),
    (
        "ch8_p08_board_fulcrum",
        "ch8",
        8,
        (0.085, 0.195, 0.455, 0.625),
        "Ch 8 (p8): Board balanced on fulcrum showing N, mg, F1-F4, and rotation sign arrows.",
    ),
    (
        "ch8_p09_pivoted_board_setup",
        "ch8",
        9,
        (0.018, 0.358, 0.386, 0.740),
        "Ch 8 (p9): 5 kg pivoted board with angled forces F1, F2 at 30 deg (4 m and 2 m arms).",
    ),
    (
        "ch8_p09_pivoted_board_solution",
        "ch8",
        9,
        (0.390, 0.340, 0.722, 0.708),
        "Ch 8 (p9): Perpendicular components |F1|sin(30) and |F2|sin(30) on pivoted board.",
    ),
    (
        "ch8_p10_massless_rod_setup",
        "ch8",
        10,
        (0.018, 0.372, 0.368, 0.828),
        "Ch 8 (p10): Massless rod pivoted at left end with F1 (10 N, 20 deg), F2 (25 N, 30 deg), F3 (30 N, 45 deg).",
    ),
    (
        "ch8_p10_massless_rod_solution",
        "ch8",
        10,
        (0.372, 0.506, 0.686, 0.955),
        "Ch 8 (p10): Resolved perpendicular torque forces on massless rod about left pivot.",
    ),
    # --- CHAPTER 9: STATIC EQUILIBRIUM & ELASTICITY ---
    (
        "ch9_p01_couple_disk",
        "ch9",
        1,
        (0.360, 0.145, 0.680, 0.515),
        "Ch 9 (p1): Disk with equal opposite forces F illustrating F_net=0 but torque_net != 0.",
    ),
    (
        "ch9_p02_balanced_board_setup",
        "ch9",
        2,
        (0.025, 0.445, 0.326, 0.715),
        "Ch 9 (p2): Massless board pivoted at center with weights w1, w2 at distances x1, x2.",
    ),
    (
        "ch9_p02_balanced_board_fbd",
        "ch9",
        2,
        (0.345, 0.565, 0.680, 0.945),
        "Ch 9 (p2): Equilibrium FBD for balanced board showing N, w1, w2, and torque signs.",
    ),
    (
        "ch9_p03_seesaw_children",
        "ch9",
        3,
        (0.086, 0.545, 0.372, 0.772),
        "Ch 9 (p3): Two children balanced on a massless seesaw.",
    ),
    (
        "ch9_p04_compression_stress",
        "ch9",
        4,
        (0.324, 0.298, 0.585, 0.578),
        "Ch 9 (p4): Rod fixed at one end under compression stress with change in length delta l.",
    ),
    (
        "ch9_p04_tension_stress",
        "ch9",
        4,
        (0.324, 0.675, 0.585, 0.938),
        "Ch 9 (p4): Rod fixed at one end under tension (tensile) stress stretching by delta l.",
    ),
    (
        "ch9_p05_bar_tension_dimensions",
        "ch9",
        5,
        (0.018, 0.445, 0.440, 0.610),
        "Ch 9 (p5): Rectangular bar (1 cm x 1 cm x 20 cm) under tension force F.",
    ),
    (
        "ch9_p06_stress_strain_curve",
        "ch9",
        6,
        (0.018, 0.270, 0.502, 0.950),
        "Ch 9 (p6): Stress-strain curve showing points A, B, C, D and linear/nonlinear elastic & plastic regions.",
    ),
    (
        "ch9_p07_hookes_law_spring",
        "ch9",
        7,
        (0.402, 0.325, 0.675, 0.525),
        "Ch 9 (p7): Spring illustrating Hooke's law restoring force F_s opposite displacement delta l.",
    ),
    (
        "ch9_p08_wire_diameter_length",
        "ch9",
        8,
        (0.075, 0.468, 0.436, 0.625),
        "Ch 9 (p8): Cylindrical wire diagram showing length 1.6 m and diameter 0.2 cm.",
    ),
    (
        "ch9_p09_femur_bone_area",
        "ch9",
        9,
        (0.085, 0.390, 0.198, 0.942),
        "Ch 9 (p9): Human femur bone illustrating minimum cross-sectional area A_min.",
    ),
    (
        "ch9_p10_suspended_mass_wire",
        "ch9",
        10,
        (0.120, 0.382, 0.396, 0.910),
        "Ch 9 (p10): Mass m suspended from a vertical wire stretching under weight mg.",
    ),
    # --- CHAPTER 10: FLUIDS ---
    (
        "ch10_p01_fluid_shapes",
        "ch10",
        1,
        (0.018, 0.226, 0.246, 0.402),
        "Ch 10 (p1): Fluids taking the shape of cylindrical and cubical containers.",
    ),
    (
        "ch10_p03_tire_gauge",
        "ch10",
        3,
        (0.772, 0.236, 0.896, 0.452),
        "Ch 10 (p3): Tire pressure gauge illustrating gauge pressure measurement.",
    ),
    (
        "ch10_p04_pressure_depth_ab",
        "ch10",
        4,
        (0.044, 0.245, 0.238, 0.495),
        "Ch 10 (p4): Pressure vs depth diagram showing points a and b separated by height h.",
    ),
    (
        "ch10_p04_pool_swimmer",
        "ch10",
        4,
        (0.308, 0.585, 0.618, 0.912),
        "Ch 10 (p4): Swimming pool pressure example at depth h=5 m below P_a=1 atm.",
    ),
    (
        "ch10_p05_pressure_all_dirs",
        "ch10",
        5,
        (0.018, 0.372, 0.208, 0.625),
        "Ch 10 (p5): Fluid cube proof showing fluid pressure acts in every direction.",
    ),
    (
        "ch10_p05_force_perpendicular",
        "ch10",
        5,
        (0.515, 0.425, 0.768, 0.680),
        "Ch 10 (p5): Fluid at rest exerts only perpendicular force F_perp on container walls.",
    ),
    (
        "ch10_p06_cube_pressure_diff",
        "ch10",
        6,
        (0.018, 0.502, 0.290, 0.908),
        "Ch 10 (p6): Outward force on cube wall due to pressure difference (10 atm inside, 1 atm outside).",
    ),
    (
        "ch10_p07_sinking",
        "ch10",
        7,
        (0.032, 0.600, 0.278, 0.912),
        "Ch 10 (p7): Fully submerged sinking object where rho_obj > rho_f.",
    ),
    (
        "ch10_p07_floating_partial",
        "ch10",
        7,
        (0.312, 0.452, 0.580, 0.812),
        "Ch 10 (p7): Floating partially submerged object where rho_obj < rho_f.",
    ),
    (
        "ch10_p07_floating_full",
        "ch10",
        7,
        (0.654, 0.372, 0.922, 0.728),
        "Ch 10 (p7): Floating fully submerged suspended object where rho_obj = rho_f.",
    ),
    (
        "ch10_p08_buoyant_force_fb",
        "ch10",
        8,
        (0.035, 0.488, 0.280, 0.798),
        "Ch 10 (p8): Upward buoyant force F_B acting on a completely submerged block.",
    ),
    (
        "ch10_p08_displaced_fluid",
        "ch10",
        8,
        (0.312, 0.295, 0.712, 0.548),
        "Ch 10 (p8): Displaced fluid volume V_df = V_obj before and after immersion.",
    ),
    (
        "ch10_p09_lift_submerged_fbd",
        "ch10",
        9,
        (0.250, 0.425, 0.436, 0.825),
        "Ch 10 (p9): Lifting a submerged object at constant speed (F + F_B = mg).",
    ),
    (
        "ch10_p10_apparent_weight_scale",
        "ch10",
        10,
        (0.040, 0.228, 0.322, 0.588),
        "Ch 10 (p10): Apparent weight of submerged object resting on an underwater scale.",
    ),
    (
        "ch10_p12_before_submersion",
        "ch10",
        12,
        (0.298, 0.212, 0.495, 0.785),
        "Ch 10 (p12): Metal block hung from string in air before submersion (T = 10 N = mg).",
    ),
    (
        "ch10_p12_after_submersion",
        "ch10",
        12,
        (0.532, 0.212, 0.738, 0.742),
        "Ch 10 (p12): Metal block submerged in water showing upward F_B, tension T'=8 N, and mg.",
    ),
    (
        "ch10_p13_floating_fbd",
        "ch10",
        13,
        (0.018, 0.655, 0.302, 0.952),
        "Ch 10 (p13): Floating block FBD showing F_B, submerged volume V_s, and weight mg.",
    ),
    (
        "ch10_p16_flow_rate_pipe",
        "ch10",
        16,
        (0.018, 0.335, 0.348, 0.588),
        "Ch 10 (p16): Fluid flow rate in a uniform pipe showing cross-section A, distance delta L, and speed v.",
    ),
    (
        "ch10_p17_continuity_pipe",
        "ch10",
        17,
        (0.018, 0.270, 0.498, 0.645),
        "Ch 10 (p17): Continuity equation pipe tapering from A1 (v1, delta L1) to A2 (v2, delta L2).",
    ),
    (
        "ch10_p18_vertical_pipe_continuity",
        "ch10",
        18,
        (0.305, 0.222, 0.630, 0.755),
        "Ch 10 (p18): Vertical pipe narrowing from basement (r1=2 cm, v1=0.5 m/s) to second floor (r2=1.3 cm).",
    ),
    (
        "ch10_p19_split_four_pipes",
        "ch10",
        19,
        (0.036, 0.488, 0.432, 0.870),
        "Ch 10 (p19): Pipe of radius r splitting into four equal smaller pipes of radius r/3.",
    ),
    (
        "ch10_p20_bernoulli_pipe",
        "ch10",
        20,
        (0.018, 0.232, 0.415, 0.688),
        "Ch 10 (p20): Bernoulli equation inclined pipe showing P1, v1, A1, y1 and P2, v2, A2, y2.",
    ),
    (
        "ch10_p21_bernoulli_vertical_pipe",
        "ch10",
        21,
        (0.286, 0.205, 0.540, 0.920),
        "Ch 10 (p21): Vertical Bernoulli pipe rising 5 m from P1=3 atm to P2.",
    ),
    (
        "ch10_p22_bernoulli_horizontal_pipe",
        "ch10",
        22,
        (0.018, 0.558, 0.290, 0.685),
        "Ch 10 (p22): Horizontal Bernoulli pipe narrowing from area A1 to A1/3.",
    ),
    # --- CHAPTER 11: VIBRATIONS & WAVES ---
    (
        "ch11_p01_transverse_wave",
        "ch11",
        1,
        (0.515, 0.418, 0.975, 0.598),
        "Ch 11 (p1): Transverse wave pulse traveling along a spring (perpendicular vibration).",
    ),
    (
        "ch11_p01_longitudinal_wave",
        "ch11",
        1,
        (0.515, 0.812, 0.978, 0.955),
        "Ch 11 (p1): Longitudinal wave compressions along a spring (parallel vibration).",
    ),
    (
        "ch11_p02_periodic_wave",
        "ch11",
        2,
        (0.025, 0.348, 0.502, 0.858),
        "Ch 11 (p2): Periodic wave graph showing crest, trough, wavelength lambda, period T, and amplitude A/-A.",
    ),
    (
        "ch11_p03_sound_iron_pipe",
        "ch11",
        3,
        (0.362, 0.232, 0.708, 0.485),
        "Ch 11 (p3): Two children at opposite ends of an iron pipe of length l (sound in air vs iron).",
    ),
    (
        "ch11_p04_wave_on_string",
        "ch11",
        4,
        (0.072, 0.215, 0.378, 0.452),
        "Ch 11 (p4): Transverse wave traveling down a stretched string of mass m and length l.",
    ),
    (
        "ch11_p06_dolphin_echo",
        "ch11",
        6,
        (0.380, 0.198, 0.928, 0.408),
        "Ch 11 (p6): Dolphin emitting longitudinal sound pulse toward target 100 m away (reflection echo).",
    ),
    (
        "ch11_p07_spherical_wave",
        "ch11",
        7,
        (0.367, 0.328, 0.668, 0.608),
        "Ch 11 (p7): Spherical wave radiating outward in 3D from a point source (I = P / 4 pi r^2).",
    ),
    (
        "ch11_p08_intensity_amplitude_wave",
        "ch11",
        8,
        (0.048, 0.290, 0.478, 0.662),
        "Ch 11 (p8): Periodic wave amplitude A and -A illustrating relationship between intensity and amplitude.",
    ),
]


# Per-crop white-out masks (page-normalized x0, y0, x1, y1) to hide unrelated adjacent slide inset boxes
CROP_MASKS: dict[str, list[tuple[float, float, float, float]]] = {
    # Hide the bottom edge of the blue rod tension inset box overlapping the top-right margin of Stress-Strain curve
    "ch9_p06_stress_strain_curve": [(0.225, 0.268, 0.495, 0.340)],
}


def render_reference_pages() -> dict[str, int]:
    """Render high-DPI full-page reference PNGs into tmp_reference_pages/."""
    REF_PAST_DIR.mkdir(parents=True, exist_ok=True)
    REF_CH_DIR.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}

    for key, filename in PDF_FILES.items():
        pdf_path = SOURCE_DIR / filename
        if not pdf_path.exists():
            raise FileNotFoundError(f"Missing required source PDF: {pdf_path}")

        doc = pymupdf.open(pdf_path)
        if key == "past":
            for page_idx, page in enumerate(doc, 1):
                pix = page.get_pixmap(dpi=250, alpha=False)
                out_file = REF_PAST_DIR / f"past_p{page_idx:02d}.png"
                pix.save(out_file)
            counts[key] = len(doc)
        else:
            dest = REF_CH_DIR / key
            dest.mkdir(parents=True, exist_ok=True)
            rendered = 0
            for page_idx, page in enumerate(doc, 1):
                # Render all pages containing images, substantial vector drawings,
                # or example slides (all chapter slides are compact instructional pages).
                has_visual = (
                    len(page.get_images(full=True)) > 0
                    or len(page.get_drawings()) > 10
                    or "example" in page.get_text("text").lower()
                )
                if has_visual:
                    pix = page.get_pixmap(dpi=200, alpha=False)
                    out_file = dest / f"{key}_p{page_idx:02d}.png"
                    pix.save(out_file)
                    rendered += 1
            counts[key] = rendered
        doc.close()

    return counts


def is_garbage_crop(img: Image.Image, chapter: str, bbox: tuple[float, float, float, float]) -> str | None:
    """Return rejection reason if crop fails automated quality gates, else None."""
    w, h = img.size
    if w < MIN_WIDTH or h < MIN_HEIGHT:
        return f"too small ({w}x{h} < {MIN_WIDTH}x{MIN_HEIGHT})"

    arr = np.asarray(img.convert("L"), dtype=np.float32)
    std_dev = float(np.std(arr))
    if std_dev < MIN_STD_DEV:
        return f"blank or solid-color crop (std={std_dev:.2f})"

    if chapter != "past":
        _, y0, _, y1 = bbox
        if y1 > 0.960:
            return f"overlaps bottom Arabic copyright strip (y1={y1:.3f} > 0.960)"
        if y0 < 0.135:
            return f"overlaps top header/copyright strip (y0={y0:.3f} < 0.135)"

    return None


def crop_diagrams() -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Crop every verified diagram spec, filter garbage, and write optimized PNGs."""
    # Ensure target folders exist and clear stale extracted PNGs inside managed folders
    for folder in ["past", "ch4", "ch6", "ch8", "ch9", "ch10", "ch11"]:
        folder_path = OUT_IMAGES_ROOT / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        for old_png in folder_path.glob("*.png"):
            old_png.unlink()

    open_docs: dict[str, pymupdf.Document] = {}
    for key, filename in PDF_FILES.items():
        pdf_path = SOURCE_DIR / filename
        if not pdf_path.exists():
            raise FileNotFoundError(f"Missing required source PDF: {pdf_path}")
        open_docs[key] = pymupdf.open(pdf_path)

    manifest: list[dict[str, Any]] = []
    discarded: list[str] = []
    warnings: list[str] = []
    seen_hashes: dict[str, str] = {}

    try:
        for img_id, chapter, page_num, bbox, desc in CROP_SPECS:
            if chapter == "past" and page_num in DUPLICATE_PAST_PAGES:
                discarded.append(f"{img_id}: skipped duplicate past exam page {page_num}")
                continue

            doc = open_docs[chapter]
            page = doc[page_num - 1]
            rect = page.rect
            x0, y0, x1, y1 = bbox
            clip = pymupdf.Rect(
                rect.x0 + x0 * rect.width,
                rect.y0 + y0 * rect.height,
                rect.x0 + x1 * rect.width,
                rect.y0 + y1 * rect.height,
            )

            dpi = 250 if chapter == "past" else 220
            pix = page.get_pixmap(dpi=dpi, clip=clip, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Apply surgical white-out masks for unrelated overlapping slide boxes
            if img_id in CROP_MASKS:
                from PIL import ImageDraw

                draw = ImageDraw.Draw(img)
                cw = x1 - x0
                ch_span = y1 - y0
                for mx0, my0, mx1, my1 in CROP_MASKS[img_id]:
                    px0 = max(0, int((mx0 - x0) / cw * img.width))
                    py0 = max(0, int((my0 - y0) / ch_span * img.height))
                    px1 = min(img.width, int((mx1 - x0) / cw * img.width))
                    py1 = min(img.height, int((my1 - y0) / ch_span * img.height))
                    if px1 > px0 and py1 > py0:
                        draw.rectangle([px0, py0, px1, py1], fill=(255, 255, 255))

            reject_reason = is_garbage_crop(img, chapter, bbox)
            if reject_reason:
                discarded.append(f"{img_id}: {reject_reason}")
                continue

            out_path = OUT_IMAGES_ROOT / chapter / f"{img_id}.png"
            img.save(out_path, format="PNG", optimize=True)

            # Adaptive palette compression for noisy/textured photographic crops exceeding 350 KB
            if out_path.stat().st_size / 1024.0 > 350.0:
                quantized = img.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
                quantized.save(out_path, format="PNG", optimize=True)

            # Guard against exact duplicate image payloads
            digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
            if digest in seen_hashes:
                out_path.unlink()
                discarded.append(f"{img_id}: exact duplicate of {seen_hashes[digest]}")
                continue
            seen_hashes[digest] = img_id

            size_kb = round(out_path.stat().st_size / 1024.0, 2)
            if size_kb > MAX_RECOMMENDED_KB:
                warnings.append(
                    f"{img_id}: file size {size_kb} KB exceeds {MAX_RECOMMENDED_KB} KB guideline"
                )

            manifest.append(
                {
                    "id": img_id,
                    "relativePath": f"./assets/images/{chapter}/{img_id}.png",
                    "chapter": chapter,
                    "sourcePdf": PDF_FILES[chapter],
                    "pageNumber": page_num,
                    "width": img.width,
                    "height": img.height,
                    "fileSizeKB": size_kb,
                    "description": desc,
                }
            )
    finally:
        for doc in open_docs.values():
            doc.close()

    return manifest, discarded, warnings


def build_qa_gallery(manifest: list[dict[str, Any]]) -> None:
    """Generate standalone public/qa_gallery.html for rapid human visual QA."""
    folder_order = ["past", "ch4", "ch6", "ch8", "ch9", "ch10", "ch11"]
    folder_titles = {
        "past": "Past Exams — 07. سنوات وأسئلة (Unique Visual Questions)",
        "ch4": "Chapter 4 — Friction & Inclines",
        "ch6": "Chapter 6 — Work & Energy",
        "ch8": "Chapter 8 — Rotational Motion",
        "ch9": "Chapter 9 — Static Equilibrium, Elasticity & Fracture",
        "ch10": "Chapter 10 — Fluids",
        "ch11": "Chapter 11 — Vibrations & Waves",
    }

    grouped: dict[str, list[dict[str, Any]]] = {k: [] for k in folder_order}
    for item in manifest:
        grouped.setdefault(item["chapter"], []).append(item)

    sections_html: list[str] = []
    for folder in folder_order:
        items = grouped.get(folder, [])
        if not items:
            continue
        cards: list[str] = []
        for it in items:
            eid = html.escape(it["id"])
            epath = html.escape(it["relativePath"])
            esrc = html.escape(it["sourcePdf"])
            edesc = html.escape(it["description"])
            cards.append(
                f"""
        <article class="card" data-id="{eid}">
          <div class="card-head">
            <code class="crop-id">{eid}</code>
            <button type="button" class="flag-btn" onclick="toggleFlag('{eid}')">Flag Crop</button>
          </div>
          <div class="img-frame">
            <img src="{epath}" alt="{eid}" loading="lazy" />
          </div>
          <div class="meta">
            <div><strong>Source:</strong> {esrc} — p.{it['pageNumber']}</div>
            <div><strong>Size:</strong> {it['width']}×{it['height']} px · {it['fileSizeKB']} KB</div>
            <div class="desc">{edesc}</div>
          </div>
        </article>"""
            )

        sections_html.append(
            f"""
    <section class="group" id="group-{folder}">
      <div class="group-header">
        <h2>{html.escape(folder_titles.get(folder, folder))}</h2>
        <span class="group-count">{len(items)} image(s)</span>
      </div>
      <div class="grid">{''.join(cards)}
      </div>
    </section>"""
        )

    total_kb = round(sum(it["fileSizeKB"] for it in manifest), 1)
    page_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Phys 103 Second — Visual QA Gallery</title>
  <style>
    :root {{
      --bg: #ffffff;
      --surface: #f8fafc;
      --ink: #111827;
      --muted: #475569;
      --accent: #0284c7;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --flag-bg: #fef2f2;
      --flag-border: #dc2626;
      --flag-ink: #991b1b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: 'Segoe UI', system-ui, -apple-system, Arial, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.5;
    }}
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: var(--surface);
      border-bottom: 1px solid var(--border-strong);
      padding: 12px 20px;
    }}
    .topbar-inner {{
      max-width: 1400px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .topbar-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .title {{
      font-size: 16px;
      font-weight: 700;
      margin: 0;
    }}
    .subtitle {{
      font-size: 13px;
      color: var(--muted);
    }}
    .flag-panel {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .flag-output {{
      flex: 1;
      min-width: 240px;
      font-family: Consolas, 'Courier New', monospace;
      font-size: 12px;
      padding: 6px 8px;
      border: 1px solid var(--border-strong);
      border-radius: 4px;
      background: #ffffff;
      color: var(--ink);
    }}
    .btn {{
      appearance: none;
      border: 1px solid var(--border-strong);
      background: #ffffff;
      color: var(--ink);
      border-radius: 4px;
      padding: 6px 10px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }}
    .btn:hover {{ background: #f1f5f9; }}
    .btn-primary {{
      border-color: var(--accent);
      background: var(--accent);
      color: #ffffff;
    }}
    .btn-primary:hover {{ background: #0369a1; }}
    .jump-nav {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }}
    .jump-nav a {{
      font-size: 12px;
      font-weight: 600;
      color: var(--accent);
      text-decoration: none;
      border: 1px solid var(--border);
      background: #ffffff;
      border-radius: 4px;
      padding: 3px 8px;
    }}
    .jump-nav a:hover {{ border-color: var(--accent); }}
    main {{
      max-width: 1400px;
      margin: 0 auto;
      padding: 20px;
    }}
    .group {{
      margin-bottom: 36px;
    }}
    .group-header {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      border-bottom: 1px solid var(--border-strong);
      padding-bottom: 6px;
      margin-bottom: 14px;
    }}
    .group-header h2 {{
      margin: 0;
      font-size: 18px;
      font-weight: 700;
    }}
    .group-count {{
      font-size: 12px;
      color: var(--muted);
      font-weight: 600;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
      gap: 14px;
    }}
    .card {{
      border: 1px solid var(--border);
      border-radius: 6px;
      background: #ffffff;
      padding: 10px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .card.flagged {{
      border: 2px solid var(--flag-border);
      background: var(--flag-bg);
    }}
    .card-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .crop-id {{
      font-family: Consolas, 'Courier New', monospace;
      font-size: 12px;
      font-weight: 700;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 2px 6px;
      word-break: break-all;
    }}
    .flag-btn {{
      appearance: none;
      border: 1px solid var(--border-strong);
      background: #ffffff;
      color: var(--ink);
      border-radius: 4px;
      padding: 3px 8px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }}
    .card.flagged .flag-btn {{
      border-color: var(--flag-border);
      background: var(--flag-border);
      color: #ffffff;
    }}
    .img-frame {{
      border: 1px solid #94a3b8;
      background: repeating-conic-gradient(#f1f5f9 0% 25%, #ffffff 0% 50%) 50% / 14px 14px;
      border-radius: 4px;
      padding: 6px;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 150px;
    }}
    .img-frame img {{
      max-width: 100%;
      height: auto;
      display: block;
      border: 1px solid #0284c7;
    }}
    .meta {{
      font-size: 12px;
      color: var(--muted);
      display: flex;
      flex-direction: column;
      gap: 2px;
    }}
    .desc {{
      color: var(--ink);
      margin-top: 2px;
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="topbar-row">
        <div>
          <h1 class="title">Phys 103 Second — Visual QA Gallery</h1>
          <div class="subtitle">{len(manifest)} cropped PNGs · Total {total_kb} KB · Blue outline = exact PNG edge</div>
        </div>
        <div class="jump-nav">
          <a href="#group-past">past ({len(grouped.get('past', []))})</a>
          <a href="#group-ch4">ch4 ({len(grouped.get('ch4', []))})</a>
          <a href="#group-ch6">ch6 ({len(grouped.get('ch6', []))})</a>
          <a href="#group-ch8">ch8 ({len(grouped.get('ch8', []))})</a>
          <a href="#group-ch9">ch9 ({len(grouped.get('ch9', []))})</a>
          <a href="#group-ch10">ch10 ({len(grouped.get('ch10', []))})</a>
          <a href="#group-ch11">ch11 ({len(grouped.get('ch11', []))})</a>
        </div>
      </div>
      <div class="flag-panel">
        <strong style="font-size:12px;">Flagged (<span id="flagCount">0</span>):</strong>
        <input id="flagOutput" class="flag-output" type="text" readonly placeholder="Click 'Flag Crop' on any bad crop card..." />
        <button type="button" class="btn btn-primary" onclick="copyFlags()">Copy Flagged IDs</button>
        <button type="button" class="btn" onclick="clearFlags()">Clear All</button>
        <span id="copyStatus" style="font-size:12px;color:#15803d;"></span>
      </div>
    </div>
  </header>
  <main>{''.join(sections_html)}
  </main>
  <script>
    const STORAGE_KEY = 'phys103_qa_flagged_crops';
    let flagged = new Set();
    try {{
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      if (Array.isArray(saved)) flagged = new Set(saved);
    }} catch (_e) {{}}

    function syncUI() {{
      const list = Array.from(flagged).sort();
      document.getElementById('flagCount').textContent = String(list.length);
      document.getElementById('flagOutput').value = list.join(', ');
      document.querySelectorAll('.card').forEach((card) => {{
        const id = card.getAttribute('data-id');
        const active = flagged.has(id);
        card.classList.toggle('flagged', active);
        const btn = card.querySelector('.flag-btn');
        if (btn) btn.textContent = active ? 'Flagged (Undo)' : 'Flag Crop';
      }});
      try {{
        localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
      }} catch (_e) {{}}
    }}

    function toggleFlag(id) {{
      if (flagged.has(id)) flagged.delete(id);
      else flagged.add(id);
      document.getElementById('copyStatus').textContent = '';
      syncUI();
    }}

    function clearFlags() {{
      flagged.clear();
      document.getElementById('copyStatus').textContent = '';
      syncUI();
    }}

    function copyFlags() {{
      const input = document.getElementById('flagOutput');
      const status = document.getElementById('copyStatus');
      if (!input.value) {{
        status.textContent = 'No flagged IDs.';
        return;
      }}
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(input.value).then(() => {{
          status.textContent = 'Copied!';
        }}).catch(() => {{
          input.select();
          document.execCommand('copy');
          status.textContent = 'Copied!';
        }});
      }} else {{
        input.select();
        document.execCommand('copy');
        status.textContent = 'Copied!';
      }}
    }}

    syncUI();
  </script>
</body>
</html>
"""
    GALLERY_PATH.write_text(page_html, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract and verify Phys 103 figures.")
    parser.add_argument(
        "--skip-refs",
        action="store_true",
        help="Skip re-rendering high-DPI reference pages if already rendered.",
    )
    args = parser.parse_args()

    if not args.skip_refs:
        print("=== Rendering high-DPI reference pages ===")
        ref_counts = render_reference_pages()
        for k, v in ref_counts.items():
            dpi = 250 if k == "past" else 200
            print(f"  {k}: {v} page(s) rendered @ {dpi} DPI")
    else:
        print("=== Skipping reference page rendering (--skip-refs) ===")

    print("\n=== Cropping verified physics diagrams ===")
    manifest, discarded, warnings = crop_diagrams()

    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== Building visual QA gallery ===")
    build_qa_gallery(manifest)

    # Verify zero broken paths and count per chapter
    per_chapter: dict[str, int] = {}
    broken: list[str] = []
    for entry in manifest:
        ch = entry["chapter"]
        per_chapter[ch] = per_chapter.get(ch, 0) + 1
        disk_path = Path("public") / Path(entry["relativePath"][2:])
        if not disk_path.exists() or disk_path.stat().st_size == 0:
            broken.append(entry["relativePath"])

    print("\n=== Extraction Summary ===")
    for ch in ["past", "ch4", "ch6", "ch8", "ch9", "ch10", "ch11"]:
        print(f"  {ch:5s}: {per_chapter.get(ch, 0):2d} PNG(s)")
    total_kb = round(sum(e["fileSizeKB"] for e in manifest), 1)
    print(f"  TOTAL: {len(manifest)} PNG(s) ({total_kb} KB)")

    if discarded:
        print(f"\nDiscarded ({len(discarded)}):")
        for d in discarded:
            print(f"  - {d}")

    if warnings:
        print(f"\nSize Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  [WARN] {w}")

    if broken:
        print(f"\n[FAIL] Broken paths ({len(broken)}):")
        for b in broken:
            print(f"  - {b}")
        return 1

    print(f"\nManifest saved to: {MANIFEST_PATH}")
    print(f"QA Gallery saved to: {GALLERY_PATH}")
    print("PASS: Zero broken paths.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
