# Domain Adaptation Playbook

`learning-engine` decouples **Pedagogy & Taste (Immutable Engine + Oracles)** from **Subject Knowledge (JSON Profile)**. Any model can adapt it to a new domain in 4 steps without editing HTML, CSS, or JavaScript:

| Target Domain | Triage Focus | Anatomy (`}` Underbraces) Focus | Quantitative Truth (`verifyExpr`) |
| :--- | :--- | :--- | :--- |
| **Operations Research** | Max/Min sign flips, RHS range traps, unbalanced grids, B&B fathoming | Bellman DP, $y^* = c_B B^{-1}$, Reduced Cost $DS_j$, Inventory balance | Exact simplex/DP/sensitivity expressions |
| **Microeconomics** | Substitution vs. income sign, MR vs. P, tax incidence, Nash vs. dominant strategy | Lerner markup, Slutsky decomposition, MRS tangency, DWL triangle | Exact elasticity, equilibrium, DWL, surplus math |
| **Algorithms / CS** | Greedy vs. DP vs. Divide & Conquer, amortized vs. worst-case | Recurrence relations $T(n)$, Big-O terms, hash load factor | Recurrence / bit-math / complexity evaluations |
| **Physics / Engineering** | Conservation law selection, reference frame flips, sign conventions | Free-body/energy/Kirchhoff equations with physical units | Exact SI numerical evaluations |
| **Law / Medicine / Languages** | Case triage / differential diagnosis / grammar case selection | Statutory elements / diagnostic criteria / morphosyntactic slots | Use `mcq` + `wordbank` drills (no `verifyExpr` needed) |

## Zero-Lock-In Principles

1. **No hardcoded local paths**: Every script resolves paths relative to the repository root.
2. **No mandatory paid APIs**: `video/render_3b1b.py` runs in `$0` captions-only mode automatically when `ELEVENLABS_API_KEY` is unset, and upgrades seamlessly to ElevenLabs Flash v2.5 (`0.5 credits/char`) when provided.
3. **Self-auditing feedback loop**: Every generated profile is scored (`0–100`) on schema integrity, mathematical truth (`verifyExpr`), psychometric option parity, geometric non-overlap, and WCAG 2.1 contrast.
