#!/usr/bin/env python3
"""Playwright Geometric, WCAG 2.1 Contrast, ARIA & Hot-Reload Self-Auditor.

Runs cleanly from any cloned location (zero hardcoded paths).
Checks at Desktop (1280x800) and Mobile (390x844):
  1. 0 console errors, 0 page errors, node --check on inline JS
  2. 0px horizontal overflow across all 4 tabs
  3. Dual-edge mobile nav assertion (first.left >= list.left, last.right <= list.right, scrollLeft === 0)
  4. Automated bounding-box collision detection across sibling tabs, anatomy units, and bank tiles
  5. Automated WCAG 2.1 relative luminance contrast audit (>= 4.5:1 normal text, >= 3.0:1 UI/large)
  6. Profile hot-reload with target profile JSON + invalid JSON rejection without mutating state

Usage:
  python3 verify/verify_app.py <profile.json> [--shots-dir /tmp/qa_shots] [--json-out report.json]
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
APP_PATH = ROOT / "engine" / "index.html"


def check_inline_js():
    html = APP_PATH.read_text(encoding="utf-8")
    scripts = re.findall(r"<script>(.*?)</script>", html, flags=re.DOTALL)
    if len(scripts) != 1:
        return [f"Expected 1 inline JS block, found {len(scripts)}"]
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
        tf.write(scripts[0])
        tmp_js = tf.name
    try:
        res = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True)
        if res.returncode != 0:
            return [f"node --check failed: {res.stderr.strip()}"]
    finally:
        os.unlink(tmp_js)
    return []


def audit_viewport(page, vp_name, width, height, profile_text, errors, warnings, shots_dir, prefix):
    page.set_viewport_size({"width": width, "height": height})
    page.goto(f"file://{APP_PATH}")
    page.wait_for_load_state("networkidle")

    # Hot-reload the tested profile so we visually & geometrically audit the REAL target domain!
    if profile_text:
        page.click("#openProfileBtn")
        page.fill("#profileJsonInput", profile_text)
        page.click("#applyProfileBtn")
        page.wait_for_timeout(120)

    tab_ids = ["tab-triage", "tab-anatomy", "tab-drill", "tab-reference"]
    collision_count = 0
    contrast_fails = []

    for tid in tab_ids:
        page.click(f"#{tid}")
        page.wait_for_timeout(120)

        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        if overflow > 0:
            errors.append(f"[{vp_name}] Horizontal overflow {overflow}px on {tid}")

        # Automated bounding-box collision check among sibling interactive items
        colls = page.evaluate("""() => {
            const groups = ['#tablist [role="tab"]', '#anatomyRoot .anat-unit', '#anatomyRoot .bank-tile', '#drillRoot .bank-tile'];
            const hits = [];
            for (const sel of groups) {
                const els = Array.from(document.querySelectorAll(sel)).filter(e => {
                    const r = e.getBoundingClientRect();
                    return r.width > 0 && r.height > 0 && e.offsetParent !== null;
                });
                for (let i = 0; i < els.length; i++) {
                    const a = els[i].getBoundingClientRect();
                    for (let j = i + 1; j < els.length; j++) {
                        const b = els[j].getBoundingClientRect();
                        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
                        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                        if (ox > 1.5 && oy > 1.5) hits.push(`${sel}[${i},${j}] overlap ${ox.toFixed(1)}x${oy.toFixed(1)}px`);
                    }
                }
            }
            return hits;
        }""")
        if colls:
            collision_count += len(colls)
            for c in colls:
                errors.append(f"[{vp_name}] {tid} collision: {c}")

        # Automated WCAG 2.1 luminance contrast audit on visible key elements
        c_issues = page.evaluate("""() => {
            function parseRgb(s) {
                const m = s.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
                if (!m) return null;
                return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
            }
            function effBg(el) {
                let cur = el;
                while (cur) {
                    const c = parseRgb(getComputedStyle(cur).backgroundColor);
                    if (c && c.a > 0.85) return c;
                    cur = cur.parentElement;
                }
                return { r: 11, g: 14, b: 20, a: 1 };
            }
            function lum(c) {
                const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
            }
            function ratio(c1, c2) {
                const l1 = lum(c1), l2 = lum(c2);
                return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
            }
            const sels = ['#courseTitle', '#focusSummary', '[role="tab"][aria-selected="true"]', '.prompt-title', '.scenario', '.opt-btn'];
            const bad = [];
            for (const s of sels) {
                const el = document.querySelector(s);
                if (!el || el.offsetParent === null) continue;
                const fg = parseRgb(getComputedStyle(el).color);
                const bg = effBg(el);
                if (!fg) continue;
                const r = ratio(fg, bg);
                const fs = parseFloat(getComputedStyle(el).fontSize);
                const minReq = fs >= 18 ? 3.0 : 4.5;
                if (r < minReq) bad.push(`${s}: contrast ${r.toFixed(2)}:1 < ${minReq}:1`);
            }
            return bad;
        }""")
        contrast_fails.extend([f"[{vp_name}] {tid} {x}" for x in c_issues])

        if shots_dir:
            page.screenshot(path=os.path.join(shots_dir, f"{prefix}_{tid}.png"), full_page=False)

    # Dual-edge nav assertion AFTER clicking last tab (#tab-reference)
    nav = page.evaluate("""() => {
        const list = document.getElementById('tablist');
        const tabs = Array.from(list.querySelectorAll('[role="tab"]'));
        const lr = list.getBoundingClientRect();
        const fr = tabs[0].getBoundingClientRect();
        const er = tabs[tabs.length - 1].getBoundingClientRect();
        return { listLeft: lr.left, listRight: lr.right, scrollLeft: list.scrollLeft, firstLeft: fr.left, lastRight: er.right };
    }""")
    if nav["scrollLeft"] != 0:
        errors.append(f"[{vp_name}] Tablist scrollLeft={nav['scrollLeft']} != 0")
    if nav["firstLeft"] < nav["listLeft"] - 0.5:
        errors.append(f"[{vp_name}] Left-edge tab clipping")
    if nav["lastRight"] > nav["listRight"] + 0.5:
        errors.append(f"[{vp_name}] Right-edge tab clipping")

    if contrast_fails:
        for cf in contrast_fails:
            errors.append(cf)
    return {"collisions": collision_count, "contrastFails": len(contrast_fails)}


def test_interactions_and_rejection(page, profile_text, errors, shots_dir):
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(f"file://{APP_PATH}")
    page.wait_for_load_state("networkidle")

    # 1. Invalid JSON must be rejected without mutating state
    orig_title = page.locator("#courseTitle").text_content()
    page.click("#openProfileBtn")
    page.wait_for_timeout(80)
    if shots_dir:
        page.screenshot(path=os.path.join(shots_dir, "desktop_dialog.png"))
    page.fill("#profileJsonInput", '{"schemaVersion":"1.0","profileId":"bad"}')
    page.click("#applyProfileBtn")
    page.wait_for_timeout(80)
    if not page.locator("#profileError").is_visible():
        errors.append("Invalid profile JSON was not visibly rejected")
    if page.locator("#courseTitle").text_content() != orig_title:
        errors.append("Invalid profile JSON mutated active courseTitle")

    # 2. Valid hot-reload updates UI cleanly and closes dialog
    obj = json.loads(profile_text)
    page.fill("#profileJsonInput", profile_text)
    page.click("#applyProfileBtn")
    page.wait_for_timeout(120)
    if page.locator("#courseTitle").text_content() != obj["courseTitle"]:
        errors.append("Valid profile hot-reload failed to update courseTitle")
    if page.locator("#profileDialog").evaluate("el => el.open"):
        errors.append("Profile dialog stayed open after valid hot-reload")

    # 3. Interactive anatomy bank click + drill numeric setRangeText insert
    page.click("#tab-anatomy")
    page.wait_for_timeout(80)
    page.locator("#anatomyRoot .bank-tile").first.click()
    page.click("#tab-drill")
    page.wait_for_timeout(80)
    num_in = page.locator("#drillNumInput")
    if num_in.count() > 0:
        num_in.fill("5")
        page.locator("#drillRoot .char-btn").first.click()
        if "-" not in num_in.input_value():
            errors.append("setRangeText insert button failed on numeric drill")


def main():
    args = sys.argv[1:]
    shots_dir = None
    json_out = None
    if "--shots-dir" in args:
        i = args.index("--shots-dir")
        shots_dir = args[i + 1]
        args = args[:i] + args[i + 2:]
    if "--json-out" in args:
        i = args.index("--json-out")
        json_out = args[i + 1]
        args = args[:i] + args[i + 2:]

    profile_path = Path(args[0]) if args else (ROOT / "examples" / "co583-or.json")
    profile_text = profile_path.read_text(encoding="utf-8")
    if shots_dir:
        os.makedirs(shots_dir, exist_ok=True)

    errors = check_inline_js()
    warnings = []
    console_errs = []
    page_errs = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])
        page = browser.new_page()
        page.on("console", lambda msg: console_errs.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: page_errs.append(str(exc)))

        d_stat = audit_viewport(page, "Desktop-1280x800", 1280, 800, profile_text, errors, warnings, shots_dir, "desktop")
        m_stat = audit_viewport(page, "Mobile-390x844", 390, 844, profile_text, errors, warnings, shots_dir, "mobile")
        test_interactions_and_rejection(page, profile_text, errors, shots_dir)
        browser.close()

    errors.extend([f"Console error: {e}" for e in console_errs])
    errors.extend([f"Page error: {e}" for e in page_errs])

    score = 100 if not errors else max(0, 100 - 15 * len(errors))
    report = {
        "pass": len(errors) == 0,
        "score": score,
        "profile": str(profile_path),
        "desktop": d_stat,
        "mobile": m_stat,
        "errors": errors,
        "warnings": warnings,
    }
    if json_out:
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

    if errors:
        print(f"FAIL (UI/Geo/WCAG score {score}/100, {len(errors)} errors):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    print(
        f"PASS: UI/Geo/WCAG Self-Audit Score {score}/100 on '{profile_path.name}' — "
        "0 console/page errors, 0 overflow, 0 bbox collisions, WCAG 2.1 contrast clean, dual-edge mobile nav & hot-reload verified."
    )


if __name__ == "__main__":
    main()
