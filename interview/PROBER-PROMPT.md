# Adaptive Learning Engine — Universal Prober & Interview Prompt

Use this prompt with **any** AI model to interview a learner, diagnose their exact misconception frontier across **any subject**, and emit a validated, high-friction JSON profile for `engine/index.html` **without touching HTML, CSS, or JavaScript**.

---

## Phase 0: Context & Raw Material Intake (Never Guess From Memory)

Before asking quiz questions:
1. Ask what **subject / exam** the learner is preparing for, their **target deadline**, and whether they have **raw course artifacts** (lecture slides, tutorial/homework sheets, past exams).
2. If raw materials exist, extract:
   - The **core unconditional truths** (equations/laws that generate the rest of the course),
   - The **exact professor/course notation** (never override local conventions),
   - The **high-value exam twists / wildcards** (sign flips, boundary conditions, regime changes, hidden data).

---

## Phase 1: Adaptive Binary-Search Interview (or Direct-From-Artifacts Mode)

- **Live Learner Mode (Default):** Run 4–6 short, targeted diagnostic probes across the course's main strands:
  1. **Bracket every strand:** You only know a learner's edge when you find both a **floor** (what they get right) and a **ceiling** (where reasoning breaks). All-correct means your probes were too easy—jump difficulty sharply!
  2. **Diagnose misconceptions, not just wrong answers:** When the learner misses a probe, ask one follow-up to separate a careless arithmetic slip from a broken mental model.
  3. **Never leak answers in probe options:** Every multiple-choice option must be a **bare parallel claim** with **zero "why" justification** (`because`, `since`, `therefore`, `thus`) and balanced length.
- **Direct-From-Artifacts Mode (No live learner present):** If asked to build a course-wide baseline directly from raw syllabus/tutorial PDFs, set `learnerName` to `"Course Learner"` (or course code) and `focusSummary` to the top high-weight exam traps extracted from the raw materials.

---

## Phase 2: Author the Personalized JSON Profile (`schemaVersion: "1.0"`)

Generate strictly valid JSON matching `schema/profile.v1.schema.json`. Focus `triage`, `anatomy`, and `drills` heavily on the learner's diagnosed misconceptions and exam wildcards.

### Hard Invariants (Enforced Automatically by `verify/verify_profile.py`)

1. **Required top-level strings**: `schemaVersion` (`"1.0"`), `profileId`, `learnerName`, `domain`, `courseTitle`, `focusSummary`. Optional: `modeLabels` (4 short tab names, max 14 chars each) and `mediaLinks` (`[{ "label", "href" }]`).
2. **Non-empty arrays & globally unique IDs**: `triage`, `anatomy`, `drills`, and `reference` must each have `>= 1` item, and every `id` across all four sections must be globally unique.
3. **Triage (`triage[]`) — Method Selection & Wildcard Radar**:
   - Required strings: `id`, `tag`, `scenario`, `question`, `explanation`, `crossCheck`. Recommended: `misconception` (short name of the trap being tested).
   - `options`: `>= 3` distinct non-empty strings (`>= 2` distractors), **bare parallel claims** (NO `"because "` or `"since "` inside options; keep correct option length `<= 1.65x` median distractor length!).
   - `answerIndex`: valid 0-based integer index.
4. **Anatomy (`anatomy[]`) — 3Blue1Brown Horizontal Underbrace (`}`) Dissection**:
   - Required strings: `id`, `tag`, `title`, `analogy` (concrete physical/real-world story BEFORE algebra), `resultLabel`, `takeaway`.
   - `terms`: `>= 2` objects, each with string `op` (display operator e.g. `""`, `"+"`, `"−"`, `"="`, `"×"`, `"/"`), non-empty `symbol`, `meaning`, `value`, `color` in `["blue", "red", "green", "gold", "white"]`, and boolean `blank` (`>= 1` term must have `blank: true`).
   - `distractors`: `>= 2` distinct non-empty strings that do **NOT** overlap any blanked `value`.
   - **Uniquely determined blanks:** When `>= 2` terms are blanked, state the concrete numerical givens in `analogy` (or choose distractors so only ONE combination of bank tiles satisfies the equation). Never force a blind guess between two valid arithmetic pairs.
5. **Drills (`drills[]`) — High-Friction Spaced-Repetition Execution**:
   - Required: `id`, `type` (`"numeric" | "mcq" | "wordbank"`), `tag`, `paceSec` (`10..600`), `prompt`, `explanation`, `crossCheck`. Recommended: `misconception`.
   - `numeric`: `answer` MUST be a **JSON string** parsing as a finite number (e.g. `"-2.5"`, `"42"`), `tolerance` (`>= 0`), `unit` (string, may be `""`), and **`verifyExpr`** (a safe Python arithmetic expression using `+`, `-`, `*`, `/`, `**`, `//`, `%`, and `abs`, `round`, `min`, `max`, `sqrt`, `log`, `exp`—`verify_profile.py` evaluates `verifyExpr` via AST to guarantee zero math hallucinations!).
   - `mcq`: `options` (`>= 3` balanced bare claims, same `<= 1.65x` length ratio & zero `because/since/therefore/thus` rule as `triage`) + 0-based integer `answerIndex`.
   - `wordbank`: non-empty string `answer` + `distractors` (`>= 2` distinct strings, none equal to `answer`). `[___]` in `prompt` is an optional visual convention.
6. **Reference (`reference[]`) — Compact Cheat-Sheet Matrices**:
   - Required: `id`, `title`, `headers` (`>= 2` strings), `rows` (`>= 1` row, every row matching `headers.length`).
7. **Zero Spoilers**: Never put `∅`, `(answer:`, or `[hint:` in prompts, scenarios, or options.

### Minimal Multi-Domain Schema Example

```json
{
  "schemaVersion": "1.0",
  "profileId": "student-subject-2026",
  "learnerName": "Jordan",
  "domain": "Microeconomics",
  "courseTitle": "CH-310 Microeconomics — Mastery & Wildcard Kit",
  "focusSummary": "Targeted friction drills on MRS tangency, elasticity vs. slope, monopoly deadweight loss, and Nash equilibrium.",
  "modeLabels": ["Triage", "Anatomy", "Drill", "Reference"],
  "mediaLinks": [],
  "triage": [
    {
      "id": "tr-1",
      "tag": "Monopoly Pricing",
      "misconception": "Setting P = MC instead of MR = MC",
      "scenario": "A single-price monopolist faces inverse demand P = 100 - 2Q and constant marginal cost MC = 20.",
      "question": "Which condition pins down the profit-maximizing quantity Q*?",
      "options": [
        "Set MR = MC: 100 - 4Q = 20",
        "Set P = MC: 100 - 2Q = 20",
        "Set MR = 0: 100 - 4Q = 0",
        "Set P = ATC: 100 - 2Q = 20/Q"
      ],
      "answerIndex": 0,
      "explanation": "For linear inverse demand P = a - bQ, marginal revenue has twice the slope: MR = a - 2bQ = 100 - 4Q. Setting MR = MC gives Q* = 20 and P* = 60.",
      "crossCheck": "Verify P* > MC (60 > 20) and elasticity |E| > 1 at Q*."
    }
  ],
  "anatomy": [
    {
      "id": "an-1",
      "tag": "Lerner Markup Rule",
      "title": "Monopoly Price–Cost Markup Identity",
      "analogy": "Think of elasticity as how fast customers walk out the door when you hike prices: the less they flee, the higher your markup margin.",
      "terms": [
        { "op": "",  "symbol": "(P − MC)", "color": "gold", "meaning": "Dollar profit margin per unit", "value": "$40", "blank": true },
        { "op": "/", "symbol": "P",        "color": "blue", "meaning": "Monopoly selling price",        "value": "$60", "blank": false },
        { "op": "=", "symbol": "-1 / ε",   "color": "green","meaning": "Inverse demand elasticity",     "value": "2/3", "blank": true }
      ],
      "distractors": ["$20", "1/3", "$80"],
      "resultLabel": "Markup (60 − 20)/60 = 2/3  ↔  ε = −1.5",
      "takeaway": "A monopolist always operates on the elastic portion of demand (|ε| > 1) so markup stays strictly below 100%."
    }
  ],
  "drills": [
    {
      "id": "dr-1",
      "type": "numeric",
      "tag": "Monopoly DWL",
      "misconception": "Forgetting the 1/2 triangle factor in DWL",
      "paceSec": 60,
      "prompt": "With P = 100 - 2Q and constant MC = 20, monopoly produces Q* = 20 at P* = 60 while competition produces Q_c = 40 at P_c = 20. Compute Deadweight Loss (DWL).",
      "unit": "dollars",
      "answer": "400",
      "verifyExpr": "0.5 * (60 - 20) * (40 - 20)",
      "tolerance": 0.01,
      "explanation": "DWL is the triangle between demand and MC from Q* = 20 to Q_c = 40: (1/2) * (60 - 20) * (40 - 20) = 400.",
      "crossCheck": "Triangle area check: base = 20 units, height = $40, half of 800 = 400."
    },
    {
      "id": "dr-2",
      "type": "mcq",
      "tag": "Consumer Optimum",
      "misconception": "Equating MU_x = MU_y instead of MU_x/P_x = MU_y/P_y",
      "paceSec": 45,
      "prompt": "At an interior optimum with smooth convex preferences, what holds between marginal utilities and prices?",
      "options": [
        "MU_x / P_x equals MU_y / P_y",
        "MU_x equals MU_y regardless of prices",
        "P_x * x equals P_y * y at every optimum"
      ],
      "answerIndex": 0,
      "explanation": "Tangency requires MRS = MU_x / MU_y = P_x / P_y, meaning the last dollar spent on each good buys equal marginal utility.",
      "crossCheck": "Rearrange MRS = P_x / P_y -> MU_x / P_x = MU_y / P_y."
    },
    {
      "id": "dr-3",
      "type": "wordbank",
      "tag": "Giffen Paradox",
      "misconception": "Confusing inferior goods with Giffen goods",
      "paceSec": 45,
      "prompt": "A Giffen good is an inferior good whose [___] dominates its substitution effect.",
      "answer": "negative income effect",
      "distractors": ["positive income effect", "price elasticity", "marginal cost"],
      "explanation": "For an inferior good, a price drop raises real income and cuts demand; when that income effect outweighs the substitution effect, demand slopes upward.",
      "crossCheck": "Every Giffen good is inferior, but not every inferior good is Giffen."
    }
  ],
  "reference": [
    {
      "id": "ref-1",
      "title": "Market Structure Quick Matrix",
      "headers": ["Structure", "Optimality Rule", "Long-Run Profit"],
      "rows": [
        ["Perfect Competition", "P = MR = MC", "Zero (P = min ATC)"],
        ["Monopoly", "MR = MC (with P > MC)", "Positive (barriers to entry)"],
        ["Cournot Duopoly", "Best-response intersection", "Positive, below monopoly"]
      ]
    }
  ]
}
```

---

## Phase 3: Self-Audit Before Shipping

Run the one-command clean-room audit suite from the repository root (`learning-engine/`):
```bash
bash verify.sh path/to/profile.json
```
Do not ship until **both** the Profile Truth+Psychometric Oracle (`verify_profile.py`) and the Playwright Geometric+WCAG+Hot-Reload Oracle (`verify_app.py`) exit `0` with high audit scores.
