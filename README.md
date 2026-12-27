# Phys 103 Second

تطبيق ويب ثابت للتحضير لامتحان الفيزياء 103 (الامتحان الثاني) في جامعة العلوم والتكنولوجيا الأردنية.
React + Vite + KaTeX، بدون خادم، ويُحفظ التقدم محليًا في المتصفح (`localStorage`).

## Run locally

```bash
npm install
npm run dev        # development
npm run build      # production build -> dist/
npm run preview    # serve dist/ locally
```

## Data verification (run before every publish)

```bash
python -m venv .venv && .venv\Scripts\pip install pymupdf pillow   # first time only
.venv\Scripts\python scripts/verify_physics.py
```

Every file in `scripts/math_checks/verify_*.py` recomputes the answers in Python.
Question cap: 450 max (current: 440).

## Deploy to GitHub Pages (3 steps)

`vite.config.js` uses `base: './'`, so the build works under `https://<username>.github.io/<repo-name>/` with no changes.

```bash
# 1. Push the source to a new GitHub repository
git init && git add . && git commit -m "Phys 103 Second" && git branch -M main
git remote add origin https://github.com/<username>/<repo-name>.git && git push -u origin main

# 2. Build and publish dist/ to the gh-pages branch
npm run build && npx gh-pages -d dist

# 3. GitHub: Settings -> Pages -> Source: "Deploy from a branch" -> gh-pages / (root)
```

The site will be live at `https://<username>.github.io/<repo-name>/` after about a minute.
Updating later: repeat step 2 only.

## Notes

- `tmp_reference_pages/` (full-page PDF renders) and `source_pdfs/` are for authoring only and are git-ignored / not deployed.
- Progress can be moved between phone and PC from `الجاهزية` -> نسخ احتياطي / استعادة التقدم.
