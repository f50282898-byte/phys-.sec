# PROJECT_SPEC.md — Phys 103 Second

## 1. Mission & Exam Target

**Phys 103 Second** is a static, GitHub Pages-ready web application engineered to prepare a student at **Jordan University of Science and Technology (JUST)** — whose English reading is weak — to score **30/30** on the official **Physics 103 Second Exam**.

- **Official Exam Format:** 100% English, **15 multiple-choice questions**, **40 minutes** (`2400` seconds), **2 points per question** (`30` points total).
- **Hosting Target:** Static build deployed with `base: './'` for relative asset paths on GitHub Pages.
- **Tech Stack:** Vite + React + KaTeX + vanilla CSS editorial design system (zero UI kits, zero Tailwind, zero glassmorphism, zero gradients).

---

## 2. Source PDFs (`/source_pdfs`)

Before content authoring begins, all **7 official source PDFs** must be placed in `/source_pdfs`:

1. **Ch 4:** Friction & Inclines
2. **Ch 6:** Work & Energy
3. **Ch 8:** Rotational Motion
4. **Ch 9:** Static Equilibrium & Elasticity
5. **Ch 10:** Fluids
6. **Ch 11:** Vibrations & Waves
7. **Past Exams PDF:** Screenshot-based past exam questions

---

## 3. Hard Question Budget (MAX 450 Total)

The application MUST NEVER exceed **450 total questions** across all data files (`src/data/questions/`, `src/data/exams/`, and `checkQuestions` inside `src/data/lessons/`).

| Category | Target Count | Location | Notes |
| --- | ---: | --- | --- |
| Chapter slide questions | 60 | `src/data/questions/` | Verified directly from Ch 4, 6, 8, 9, 10, 11 slides |
| Unique past exam questions | 15 | `src/data/questions/` | Visually verified from high-DPI renders; deduplicated |
| Predicted calculation bank | 240 | `src/data/questions/` | Numerical problems, Python-verified |
| Theory / memorization bank | 45 | `src/data/questions/` | Concept checks, units, proportionality, definitions |
| Mock exam questions (4 exams × 15) | 60 | `src/data/exams/` | **0% overlap** with `src/data/questions/` (ID or stem) |
| In-lesson check questions | 20 | `src/data/lessons/` | Unique comprehension checks inside chapter lessons |
| **Target Total** | **440** | All data folders | **Hard ceiling: 450** |

---

## 4. Zero-Hallucination Rules (NON-NEGOTIABLE)

1. **NO BLIND TEXT EXTRACTION:**
   JUST lecture PDFs use custom math font encodings that produce garbled Unicode (`ð`, `Ð`, `\ufffd`, Private Use Area characters, `(cid:...)`, and Win-1252/UTF-8 mojibake) when extracted as raw text. Every equation and symbol MUST be inspected visually and cleanly rewritten in valid KaTeX LaTeX (`$...$` for inline math, `$$...$$` for display math).

2. **NO BLIND OCR:**
   The Past Exams PDF consists of screenshots where OCR misreads digits (for example, Page 8 kinetic energy is `8000 J`, **NOT** `3000 J`; Pages 5 and 11 are duplicates). Every past-exam number, unit, and option MUST be verified visually from high-DPI rendered page images (`pymupdf` / `Pillow`) and cross-checked with Python math against the provided options.

3. **NO MENTAL MATH:**
   Every numerical question MUST be calculated and verified using a Python script stored under `scripts/math_checks/`. Each calculation MUST explicitly use `g = 9.8` or `g = 10` matching the exact wording in the question stem. Verified numerical questions MUST include `"verifiedByPython": true` and a `pythonCheckRef` pointing to the verification script/case.

4. **NO ORPHAN FIGURES:**
   Never write phrases referencing a visual (`shown`, `figure`, `fig.`, `diagram`, `graph`, `below`, `U-tube`, `seesaw`, `pivoted rod`) unless a verified cropped PNG under `public/assets/images/...` (referenced via relative `./assets/images/...`) OR a valid custom parametric inline `svgDiagram` (drawn with the exact numbers of that question) is attached.

5. **NO ABSOLUTE ASSET PATHS:**
   All `imagePath` values MUST start with `./assets/images/` (never `/assets/images/...` and never containing `..`) so GitHub Pages subpath deployments never break.

6. **0% BANK / EXAM OVERLAP:**
   No question in `src/data/exams/` may share an `id` or normalized `stem` with any question in `src/data/questions/`. All IDs and normalized stems across the entire app must be unique.

---

## 5. Language, Tone & Pedagogical Rules

- **Question stems & answer options:** **100% English**, matching JUST exam phrasing.
- **UI navigation & labels:** Plain everyday Arabic:
  - `الشرح` (Lessons)
  - `بنك الأسئلة` (Question Bank)
  - `الامتحانات` (Mock Exams)
  - `أخطائي` (Mistake Notebook)
  - `الجاهزية` (Readiness Tracker)
- **Explanations (`explanationAr`):** Deep, whiteboard-style Arabic — simple enough for a 12-year-old, academically accurate, step-by-step, and highlighting key English exam keywords. Minimum length: **80 characters**.
- **Wrong-option breakdown (`whyWrong`):** Mandatory explanation for every incorrect option index explaining the exact trap/mistake that leads to it.

---

## 6. Human Editorial Design System

- **Page background:** `#FFFFFF`
- **Subtle paper surface:** `#F8FAFC`
- **Primary ink:** `#111827`
- **Accent (calm sky blue):** `#0284C7` (hover `#0369A1`, subtle tint `#F0F9FF`)
- **Borders:** `1px solid #E2E8F0`
- **Border radius:** sharp editorial `4px–6px`
- **Forbidden:** gradients, glassmorphism, bloated rounded AI pills, emojis in UI.

---

## 7. Canonical JSON Schemas

### 7.1 Question Object (`src/data/questions/*.json`, `src/data/exams/*.json`, or `lesson.checkQuestions[]`)

```json
{
  "id": "ch6_calc_001",
  "chapter": "ch6",
  "source": "predicted_calc",
  "isNumerical": true,
  "gValue": 9.8,
  "verifiedByPython": true,
  "pythonCheckRef": "scripts/math_checks/ch6_checks.py::check_ch6_calc_001",
  "stem": "A 4.0 kg block slides down a frictionless incline...",
  "options": [
    "$12.0\\text{ J}$",
    "$24.0\\text{ J}$",
    "$39.2\\text{ J}$",
    "$78.4\\text{ J}$"
  ],
  "correctIndex": 2,
  "imagePath": "./assets/images/ch6/example_01.png",
  "svgDiagram": null,
  "explanationAr": "شرح تفصيلي بأسلوب السبورة باللغة العربية (>= 80 حرفًا) مع توضيح الكلمات المفتاحية الإنجليزية...",
  "whyWrong": {
    "0": "سبب خطأ الخيار الأول...",
    "1": "سبب خطأ الخيار الثاني...",
    "3": "سبب خطأ الخيار الرابع..."
  }
}
```

- Allowed `chapter` values: `ch4`, `ch6`, `ch8`, `ch9`, `ch10`, `ch11`.
- Allowed `source` values: `slide`, `past_exam`, `predicted_calc`, `theory`, `mock_exam`, `lesson_check`.
- `imagePath` is optional unless referenced visually (and mutually supplemented by `svgDiagram` when needed).
- `svgDiagram`, when non-null, must contain `<svg` and be well-formed XML.

### 7.2 Lesson File (`src/data/lessons/chX.json`)

```json
{
  "chapter": "ch4",
  "titleAr": "الفصل 4: الاحتكاك والسطح المائل",
  "titleEn": "Chapter 4: Friction & Inclines",
  "sections": [],
  "checkQuestions": []
}
```

### 7.3 Exam File (`src/data/exams/exam_X.json`)

```json
{
  "id": "exam_1",
  "titleAr": "النموذج الامتحاني 1",
  "durationSeconds": 2400,
  "questions": []
}
```

### 7.4 Glossary File (`src/data/glossary.json`)

Array of `{ "termEn": "...", "meaningAr": "...", "chapter": "ch4", "examTipAr": "..." }` entries.

---

## 8. Mandatory Automated QA Gate

Run after **every** content or code phase:

```powershell
.venv\Scripts\python.exe scripts/verify_physics.py
```

The script exits with a **non-zero exit code** if ANY of the following occur:

1. Corrupted PDF font characters / mojibake (`ð`, `Ð`, `\ufffd`, `þ`, `Þ`, PUA characters, `(cid:...)`, UTF-8/Win-1252 mojibake, illegal control chars).
2. Unbalanced or empty `$` / `$$` LaTeX delimiters in any JSON string.
3. Any numerical question missing `"verifiedByPython": true`, or any question with duplicate/empty options or invalid `correctIndex`.
4. Any question stem containing visual trigger words (`shown`, `figure`, `fig.`, `diagram`, `graph`, `below`, `U-tube`, `seesaw`, `pivoted rod`) without an existing valid `imagePath` in `public/` or valid inline `svgDiagram`.
5. Any `imagePath` that does not start with `./assets/images/`, contains `..`, or points to a missing/empty file in `public/`.
6. Any duplicate question `id`, duplicate normalized `stem`, >0% overlap between `questions/` and `exams/`, or total question count > **450**.
7. Any `explanationAr` shorter than 80 characters or missing/incomplete `whyWrong` breakdown.
