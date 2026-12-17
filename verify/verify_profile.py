#!/usr/bin/env python3
"""Truth + Psychometric + Schema Self-Audit Oracle for learning-engine profiles.

Checks:
  1. Hard schema & structural invariants (unique IDs, required fields, >=2 distractors, zero spoilers)
  2. Safe AST Mathematical Truth Oracle (evaluates `verifyExpr` on numeric drills -> 0 math hallucinations)
  3. Psychometric Fairness Audit (MCQ option-length parity <= 1.65x, zero 'because/since' leaks in options, misconception tagging)
  4. Emits a 0-100 Self-Audit Quality Score (and optional JSON report via --json-out)

Usage:
  python3 verify/verify_profile.py <profile.json> [--json-out report.json]
  python3 verify/verify_profile.py --from-html engine/index.html
"""
import ast
import json
import math
import operator
import re
import statistics
import sys

ALLOWED_COLORS = {"blue", "red", "green", "gold", "white"}
SPOILER_PATTERNS = [
    ("∅", "forbidden zero-ending spoiler symbol '∅'"),
    ("(answer:", "inline spoiler '(answer:'"),
    ("[hint:", "inline spoiler '[hint:'"),
]
WHY_LEAK_RE = re.compile(r"\b(because|since|therefore|thus)\b", re.IGNORECASE)

SAFE_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
SAFE_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
SAFE_FUNCS = {
    "abs": abs, "round": round, "min": min, "max": max,
    "sqrt": math.sqrt, "log": math.log, "exp": math.exp,
}


def safe_eval_math(expr):
    """Safely evaluate a pure arithmetic expression via Python AST (zero arbitrary code execution)."""
    tree = ast.parse(expr, mode="eval")

    def _ev(node):
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_UNARY:
            return SAFE_UNARY[type(node.op)](_ev(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in SAFE_BINOPS:
            return SAFE_BINOPS[type(node.op)](_ev(node.left), _ev(node.right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in SAFE_FUNCS:
            return float(SAFE_FUNCS[node.func.id](*[_ev(a) for a in node.args]))
        raise ValueError(f"Disallowed expression construct: {ast.dump(node)}")

    val = float(_ev(tree))
    if not math.isfinite(val):
        raise ValueError("Expression evaluated to non-finite number")
    return val


def _req_str(obj, key, ctx, errors):
    val = obj.get(key)
    if not isinstance(val, str) or not val.strip():
        errors.append(f"{ctx}.{key}: must be a non-empty string")
        return ""
    return val


def _no_spoilers(text, ctx, errors):
    low = text.lower()
    for pat, msg in SPOILER_PATTERNS:
        if pat in low:
            errors.append(f"{ctx}: contains {msg}")


def audit_profile(data):
    errors = []
    warnings = []
    metrics = {
        "triageCount": 0, "anatomyCount": 0, "drillCount": 0, "referenceCount": 0,
        "numericCount": 0, "verifyExprChecked": 0, "verifyExprPassed": 0,
        "mcqChecked": 0, "mcqLengthBalanced": 0, "mcqBareClaimClean": 0,
        "misconceptionTagged": 0, "misconceptionEligible": 0,
    }

    if not isinstance(data, dict):
        return {"pass": False, "score": 0, "errors": ["Root JSON must be an object"], "warnings": [], "metrics": metrics}

    if data.get("schemaVersion") != "1.0":
        errors.append("schemaVersion: must be '1.0'")
    for k in ("profileId", "learnerName", "domain", "courseTitle", "focusSummary"):
        _req_str(data, k, "root", errors)

    if "modeLabels" in data:
        ml = data["modeLabels"]
        if not isinstance(ml, list) or len(ml) != 4 or any(not isinstance(x, str) or not x.strip() or len(x) > 14 for x in ml):
            errors.append("modeLabels: must be 4 non-empty strings (<= 14 chars each)")

    if "mediaLinks" in data:
        links = data["mediaLinks"]
        if not isinstance(links, list):
            errors.append("mediaLinks: must be an array")
        else:
            for i, lk in enumerate(links):
                if not isinstance(lk, dict):
                    errors.append(f"mediaLinks[{i}]: must be an object")
                else:
                    _req_str(lk, "label", f"mediaLinks[{i}]", errors)
                    _req_str(lk, "href", f"mediaLinks[{i}]", errors)

    seen_ids = set()

    def reg_id(item, ctx):
        iid = _req_str(item, "id", ctx, errors)
        if iid:
            if iid in seen_ids:
                errors.append(f"{ctx}.id: duplicate id '{iid}'")
            seen_ids.add(iid)

    def check_mcq_psychometrics(opts, ans_idx, ctx):
        metrics["mcqChecked"] += 1
        correct_len = len(opts[ans_idx].strip())
        dist_lens = [len(o.strip()) for j, o in enumerate(opts) if j != ans_idx]
        med_dist = max(1, statistics.median(dist_lens))
        ratio = correct_len / med_dist
        if ratio <= 1.65:
            metrics["mcqLengthBalanced"] += 1
        else:
            warnings.append(f"{ctx}: correct option is {ratio:.2f}x longer than median distractor (target <= 1.65x)")
        leaks = [j for j, o in enumerate(opts) if WHY_LEAK_RE.search(o)]
        if not leaks:
            metrics["mcqBareClaimClean"] += 1
        else:
            warnings.append(f"{ctx}: option(s) {leaks} contain 'because/since/therefore' reasoning — keep options bare claims")

    # 1. Triage
    triage = data.get("triage")
    if not isinstance(triage, list) or len(triage) < 1:
        errors.append("triage: must be a non-empty array")
    else:
        metrics["triageCount"] = len(triage)
        for i, item in enumerate(triage):
            ctx = f"triage[{i}]"
            if not isinstance(item, dict):
                errors.append(f"{ctx}: must be an object")
                continue
            reg_id(item, ctx)
            metrics["misconceptionEligible"] += 1
            if isinstance(item.get("misconception"), str) and item["misconception"].strip():
                metrics["misconceptionTagged"] += 1
            for k in ("tag", "scenario", "question", "explanation", "crossCheck"):
                val = _req_str(item, k, ctx, errors)
                if k in ("scenario", "question"):
                    _no_spoilers(val, f"{ctx}.{k}", errors)
            opts = item.get("options")
            if not isinstance(opts, list) or len(opts) < 3:
                errors.append(f"{ctx}.options: must have >= 3 options")
                continue
            norm = []
            for j, o in enumerate(opts):
                if not isinstance(o, str) or not o.strip():
                    errors.append(f"{ctx}.options[{j}]: must be non-empty string")
                else:
                    _no_spoilers(o, f"{ctx}.options[{j}]", errors)
                    norm.append(o.strip().lower())
            if len(set(norm)) != len(norm):
                errors.append(f"{ctx}.options: duplicate options")
            ans_idx = item.get("answerIndex")
            if not isinstance(ans_idx, int) or isinstance(ans_idx, bool) or not (0 <= ans_idx < len(opts)):
                errors.append(f"{ctx}.answerIndex: invalid 0-based index")
            elif len(norm) == len(opts):
                check_mcq_psychometrics(opts, ans_idx, ctx)

    # 2. Anatomy
    anatomy = data.get("anatomy")
    if not isinstance(anatomy, list) or len(anatomy) < 1:
        errors.append("anatomy: must be a non-empty array")
    else:
        metrics["anatomyCount"] = len(anatomy)
        for i, item in enumerate(anatomy):
            ctx = f"anatomy[{i}]"
            if not isinstance(item, dict):
                errors.append(f"{ctx}: must be an object")
                continue
            reg_id(item, ctx)
            for k in ("tag", "title", "analogy", "resultLabel", "takeaway"):
                _req_str(item, k, ctx, errors)
            terms = item.get("terms")
            blank_vals = set()
            if not isinstance(terms, list) or len(terms) < 2:
                errors.append(f"{ctx}.terms: needs >= 2 terms")
            else:
                for j, t in enumerate(terms):
                    tctx = f"{ctx}.terms[{j}]"
                    if not isinstance(t, dict):
                        errors.append(f"{tctx}: must be an object")
                        continue
                    if not isinstance(t.get("op"), str):
                        errors.append(f"{tctx}.op: must be a string")
                    for k in ("symbol", "meaning", "value"):
                        _req_str(t, k, tctx, errors)
                    if t.get("color") not in ALLOWED_COLORS:
                        errors.append(f"{tctx}.color: must be in {sorted(ALLOWED_COLORS)}")
                    if not isinstance(t.get("blank"), bool):
                        errors.append(f"{tctx}.blank: must be boolean")
                    elif t["blank"] and isinstance(t.get("value"), str):
                        blank_vals.add(t["value"].strip())
                if not blank_vals:
                    errors.append(f"{ctx}.terms: at least one term must have blank=true")
            distractors = item.get("distractors")
            if not isinstance(distractors, list) or len(distractors) < 2:
                errors.append(f"{ctx}.distractors: needs >= 2 distractors")
            else:
                clean_d = [d.strip() for d in distractors if isinstance(d, str) and d.strip()]
                if len(clean_d) != len(distractors) or len(set(clean_d)) < 2:
                    errors.append(f"{ctx}.distractors: needs >= 2 distinct non-empty strings")
                overlap = blank_vals.intersection(clean_d)
                if overlap:
                    errors.append(f"{ctx}.distractors: overlaps blank values {sorted(overlap)}")

    # 3. Drills
    drills = data.get("drills")
    if not isinstance(drills, list) or len(drills) < 1:
        errors.append("drills: must be a non-empty array")
    else:
        metrics["drillCount"] = len(drills)
        for i, item in enumerate(drills):
            ctx = f"drills[{i}]"
            if not isinstance(item, dict):
                errors.append(f"{ctx}: must be an object")
                continue
            reg_id(item, ctx)
            dtype = item.get("type")
            if dtype not in {"numeric", "mcq", "wordbank"}:
                errors.append(f"{ctx}.type: invalid '{dtype}'")
                continue
            metrics["misconceptionEligible"] += 1
            if isinstance(item.get("misconception"), str) and item["misconception"].strip():
                metrics["misconceptionTagged"] += 1
            for k in ("tag", "prompt", "explanation", "crossCheck"):
                val = _req_str(item, k, ctx, errors)
                if k == "prompt":
                    _no_spoilers(val, f"{ctx}.{k}", errors)
            pace = item.get("paceSec")
            if not isinstance(pace, (int, float)) or isinstance(pace, bool) or not (10 <= pace <= 600):
                errors.append(f"{ctx}.paceSec: must be number in [10, 600]")

            if dtype == "numeric":
                metrics["numericCount"] += 1
                ans = _req_str(item, "answer", ctx, errors)
                num_ans = None
                try:
                    num_ans = float(ans)
                    if not math.isfinite(num_ans):
                        raise ValueError("non-finite")
                except (ValueError, TypeError):
                    errors.append(f"{ctx}.answer: must parse as finite number")
                tol = item.get("tolerance", 0)
                if not isinstance(tol, (int, float)) or isinstance(tol, bool) or tol < 0:
                    errors.append(f"{ctx}.tolerance: must be number >= 0")
                    tol = 0.0
                if not isinstance(item.get("unit", ""), str):
                    errors.append(f"{ctx}.unit: must be a string")
                vexpr = item.get("verifyExpr")
                if vexpr is not None:
                    metrics["verifyExprChecked"] += 1
                    if not isinstance(vexpr, str) or not vexpr.strip():
                        errors.append(f"{ctx}.verifyExpr: must be non-empty arithmetic string")
                    elif num_ans is not None:
                        try:
                            computed = safe_eval_math(vexpr)
                            if abs(computed - num_ans) <= max(float(tol), 1e-6):
                                metrics["verifyExprPassed"] += 1
                            else:
                                errors.append(f"{ctx}.verifyExpr mismatch: '{vexpr}' evaluated to {computed}, answer='{ans}' (tol={tol})")
                        except Exception as exc:
                            errors.append(f"{ctx}.verifyExpr failed to evaluate '{vexpr}': {exc}")
                else:
                    warnings.append(f"{ctx}: numeric drill missing verifyExpr (recommended for math truth verification)")
            elif dtype == "mcq":
                opts = item.get("options")
                if not isinstance(opts, list) or len(opts) < 3:
                    errors.append(f"{ctx}.options: needs >= 3 options")
                    continue
                for j, o in enumerate(opts):
                    if not isinstance(o, str) or not o.strip():
                        errors.append(f"{ctx}.options[{j}]: must be non-empty string")
                    else:
                        _no_spoilers(o, f"{ctx}.options[{j}]", errors)
                ans_idx = item.get("answerIndex")
                if not isinstance(ans_idx, int) or isinstance(ans_idx, bool) or not (0 <= ans_idx < len(opts)):
                    errors.append(f"{ctx}.answerIndex: invalid 0-based index")
                else:
                    check_mcq_psychometrics(opts, ans_idx, ctx)
            elif dtype == "wordbank":
                ans = _req_str(item, "answer", ctx, errors)
                distractors = item.get("distractors")
                if not isinstance(distractors, list) or len(distractors) < 2:
                    errors.append(f"{ctx}.distractors: needs >= 2 distractors")
                else:
                    clean_d = [d.strip() for d in distractors if isinstance(d, str) and d.strip()]
                    if len(clean_d) != len(distractors) or len(set(clean_d)) < 2:
                        errors.append(f"{ctx}.distractors: needs >= 2 distinct non-empty strings")
                    if ans.strip() in clean_d:
                        errors.append(f"{ctx}.distractors: overlaps answer '{ans}'")

    # 4. Reference
    refs = data.get("reference")
    if not isinstance(refs, list) or len(refs) < 1:
        errors.append("reference: must be a non-empty array")
    else:
        metrics["referenceCount"] = len(refs)
        for i, ref in enumerate(refs):
            ctx = f"reference[{i}]"
            if not isinstance(ref, dict):
                errors.append(f"{ctx}: must be an object")
                continue
            reg_id(ref, ctx)
            _req_str(ref, "title", ctx, errors)
            headers = ref.get("headers")
            rows = ref.get("rows")
            if not isinstance(headers, list) or len(headers) < 2:
                errors.append(f"{ctx}.headers: needs >= 2 columns")
                continue
            if not isinstance(rows, list) or len(rows) < 1:
                errors.append(f"{ctx}.rows: needs >= 1 row")
                continue
            for r_idx, row in enumerate(rows):
                if not isinstance(row, list) or len(row) != len(headers):
                    errors.append(f"{ctx}.rows[{r_idx}]: expected {len(headers)} cells")

    # Compute 0-100 Self-Audit Score
    # 40 pts: Schema & zero hard errors
    # 20 pts: Quantitative truth verification coverage (verifyExpr)
    # 25 pts: Psychometric fairness (length parity + bare claims)
    # 15 pts: Misconception taxonomy tagging
    schema_pts = 40 if not errors else max(0, 40 - 10 * len(errors))
    truth_pts = 20 if metrics["numericCount"] == 0 else round(20 * (metrics["verifyExprPassed"] / metrics["numericCount"]))
    if metrics["mcqChecked"] == 0:
        psych_pts = 25
    else:
        len_ratio = metrics["mcqLengthBalanced"] / metrics["mcqChecked"]
        bare_ratio = metrics["mcqBareClaimClean"] / metrics["mcqChecked"]
        psych_pts = round(15 * len_ratio + 10 * bare_ratio)
    misc_pts = 15 if metrics["misconceptionEligible"] == 0 else round(15 * (metrics["misconceptionTagged"] / metrics["misconceptionEligible"]))
    score = schema_pts + truth_pts + psych_pts + misc_pts

    return {
        "pass": len(errors) == 0,
        "score": score,
        "breakdown": {"schema": schema_pts, "mathTruth": truth_pts, "psychometrics": psych_pts, "misconceptions": misc_pts},
        "errors": errors,
        "warnings": warnings,
        "metrics": metrics,
    }


def load_from_html(html_path):
    html = open(html_path, encoding="utf-8").read()
    m = re.search(
        r'<script[^>]*id=["\']learner-profile["\'][^>]*type=["\']application/json["\'][^>]*>(.*?)</script>',
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if not m:
        raise RuntimeError("Missing <script id='learner-profile' type='application/json'>")
    return json.loads(m.group(1))


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0)
    json_out = None
    if "--json-out" in args:
        idx = args.index("--json-out")
        json_out = args[idx + 1]
        args = args[:idx] + args[idx + 2:]

    try:
        if args[0] == "--from-html":
            data = load_from_html(args[1])
        else:
            data = json.load(open(args[0], encoding="utf-8"))
    except Exception as exc:
        print(f"FAIL: JSON parse error: {exc}", file=sys.stderr)
        sys.exit(1)

    res = audit_profile(data)
    if json_out:
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)

    if not res["pass"]:
        print(f"FAIL (score {res['score']}/100, {len(res['errors'])} hard errors):", file=sys.stderr)
        for e in res["errors"]:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    m = res["metrics"]
    print(
        f"PASS: '{data['profileId']}' ({data['domain']}) — Score {res['score']}/100 "
        f"[schema {res['breakdown']['schema']}/40, truth {res['breakdown']['mathTruth']}/20, "
        f"psych {res['breakdown']['psychometrics']}/25, misc {res['breakdown']['misconceptions']}/15] | "
        f"{m['triageCount']} triage, {m['anatomyCount']} anatomy, {m['drillCount']} drills "
        f"({m['verifyExprPassed']}/{m['numericCount']} math-verified), {m['referenceCount']} refs."
    )
    for w in res["warnings"]:
        print(f"  WARN: {w}")


if __name__ == "__main__":
    main()
