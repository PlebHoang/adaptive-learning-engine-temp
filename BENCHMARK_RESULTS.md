# Cross-Model, Cross-Domain Benchmark Results

To prove that `learning-engine` is genuinely portable across **different AI models** and **unseen academic domains** (rather than overfit to Operations Research), we ran a **blinded cold-agent benchmark** using a smaller/faster model (`flash`) with zero conversation memory on an unseen university course: **CH-310 Microeconomics (Prof. Dr. Fabian T. Dehos, Fall 2025)**.

---

## 1. Benchmark Setup
- **Model Under Test:** Blinded `flash` cold agent (zero prior context).
- **Inputs Provided:** Only `interview/PROBER-PROMPT.md`, `schema/profile.v1.schema.json`, and raw CH-310 Microeconomics lecture slides & tutorial PDFs (`Tut. 1–13`, `Lec. 6–14`).
- **Constraint:** Forbidden from editing `engine/index.html` or any file in `verify/`.

## 2. Automated Clean-Room Self-Audit Results (`bash verify.sh`)

| Profile | Domain | Authored By | Profile Oracle (`verify_profile.py`) | Math Truth (`verifyExpr`) | UI / Geo / WCAG Oracle (`verify_app.py`) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| Embedded Starter | General Quant | Core Repo | **100 / 100** | 1 / 1 | **100 / 100** |
| `examples/co583-or.json` | Operations Research | Reference | **100 / 100** | 2 / 2 | **100 / 100** |
| `examples/ch310-microecon.json` | **Microeconomics** | **Blinded `flash` Cold Agent** | **100 / 100** | **6 / 6** | **100 / 100** |

### Breakdown of Blinded `flash` Profile (`examples/ch310-microecon.json`)
- **Inventory:** `8` Triage wildcards, `5` 3B1B underbraced Formula Anatomies, `10` Spaced-Repetition Drills (`6` AST-verified numeric + `2` MCQ + `2` wordbank), `4` responsive Reference matrices.
- **Syllabus fidelity:** Accurately extracted course-specific notation (`P_C = P_P + T`, `ε_D^M`, `MU = P`, Monopolistic Competition excess capacity, Bit & Beck cartel deviation) without hallucinating graduate-level topics absent from CH-310.
- **Playwright Desktop (`1280×800`) & Mobile (`390×844`):** `0` console/page errors, `0px` horizontal overflow, `0` bounding-box collisions, WCAG 2.1 luminance contrast clean, dual-edge mobile nav clean (`scrollLeft === 0`), hot-reload and invalid-JSON rejection verified.

## 3. Blind Visual & Pedagogical Review + Systemic Factory Upgrades

A separate blind reviewer graded all 8 Desktop/Mobile screenshots of the cold-generated CH-310 app on a 100-point rubric:
- **Initial Blind Score (First Cold Pass):** **90 / 100** (Visual Craft `23/25`, Responsive/Nav `24/25`, Pedagogy `20/25`, Domain Authenticity `23/25`).
- **3 Systemic Factory Upgrades Applied Immediately After Review:**
  1. **Automatic HTML Math Subscripts/Superscripts (`engine/index.html`):** Added safe `fmtMath()` rendering `P_C` → P<sub>C</sub>, `ε_D^M` → ε<sub>D</sub><sup>M</sup> automatically for all downstream models.
  2. **Content-Proportional Mobile Tabs (`engine/index.html`):** Switched `.tablist` from fixed `25%` columns to `flex: 1 1 auto` so longer labels like `Reference` keep clean right-edge padding on `390px` mobile.
  3. **Uniquely Determined Anatomy Blanks (`interview/PROBER-PROMPT.md` + `examples/ch310-microecon.json`):** Added an explicit rule requiring concrete givens in `analogy` whenever `>= 2` terms are blanked, eliminating a two-pair bank ambiguity in `an-1` (`$3.30 - $2.80 = $0.50`).
