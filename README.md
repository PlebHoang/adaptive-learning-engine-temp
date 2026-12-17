# Adaptive Learning Engine — Model-Agnostic, Self-Auditing Study & 3B1B Kit

A clean-room, zero-lock-in teaching architecture that decouples **pedagogy, visual taste, and verification oracles (Factory)** from **subject-specific learner profiles (Product)** so **any AI model** can interview a learner and generate a high-friction, exam-ready mastery kit for **any subject** without touching HTML, CSS, or JavaScript.

---

## Why This Architecture Transfers Across Models & Domains

1. **Data-Only Personalization (`schema/profile.v1.schema.json`):** Every tab label, media link, triage trap, underbraced formula, spaced-repetition drill, and reference matrix lives in a single validated JSON payload hot-reloaded into immutable `engine/index.html`.
2. **Compiled 3Blue1Brown Taste (`tokens/3b1b-chalkboard.json` + `engine/index.html` + `video/render_3b1b.py`):** Manim color-to-meaning locks, SVG horizontal curly underbraces (`}`), anti-cheat shuffled banks, reflection friction, and WCAG 2.1 dark contrast are compiled into deterministic code—never left to model prose.
3. **Self-Auditing Measurement Oracles (`verify/`):**
   - `verify/verify_profile.py`: Scores every profile (`0–100`) on **Schema Integrity (40)**, **Safe AST Math Truth (`verifyExpr`, 20)**, **Psychometric Option Fairness (25)** (length parity `<= 1.65x`, bare-claim check), and **Misconception Tagging (15)**.
   - `verify/verify_app.py`: Scores the live app (`0–100`) across Desktop (`1280×800`) and Mobile (`390×844`) on **0 console/page errors**, **`node --check`**, **0px overflow**, **dual-edge mobile nav**, **automated bounding-box collision detection**, **WCAG 2.1 luminance contrast**, and **hot-reload + invalid-JSON rejection**.
   - `verify/ste_lint.py`: Bundled zero-dependency Simplified Technical English narration linter.
4. **Zero-Cost, Clean-Room Portability (`./verify.sh`):** Runs in a sterile `HOME=/tmp/...` environment with zero hardcoded local paths and zero mandatory paid API keys (`video/render_3b1b.py` runs in `$0` captions-only mode when `ELEVENLABS_API_KEY` is unset).

---

## Quickstart

```bash
# 1. Run the full clean-room self-audit on the reference Operations Research profile
./verify.sh examples/co583-or.json

# 2. Run the full clean-room self-audit on the blind-tested Microeconomics profile
./verify.sh examples/ch310-microecon.json

# 3. Open the offline study app in any browser & click "Load Profile" to hot-reload any JSON
open engine/index.html   # or double-click engine/index.html
```

## Adapting to a New Subject (Any Model)

1. Feed `interview/PROBER-PROMPT.md` + your raw course slides/tutorials to any AI model.
2. The model runs the adaptive binary-search interview (Phase 0–1) and outputs a `schemaVersion: "1.0"` JSON profile (Phase 2).
3. Run `./verify.sh path/to/your-profile.json` and iterate until both oracles score `>= 95/100`.
4. Hot-reload your JSON in `engine/index.html` (or render a 24fps 3B1B formula video with `python3 video/render_3b1b.py path/to/your-profile.json out.mp4`).

See [`BENCHMARK_RESULTS.md`](./BENCHMARK_RESULTS.md) for the live **blinded `flash` cold-agent cross-domain benchmark** on **CH-310 Microeconomics**.
