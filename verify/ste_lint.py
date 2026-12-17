#!/usr/bin/env python3
"""Bundled zero-dependency Simplified Technical English (STE) narration linter.

Enforces concise, unambiguous spoken sentences for explainer videos:
  - Sentence length <= 25 words
  - Flags common passive-voice constructions and filler hedges
  - Reports exact spoken character count and ElevenLabs Flash v2.5 credit estimate (0.5 credits/char)
"""
import re
import sys

PASSIVE_RE = re.compile(r"\b(is|are|was|were|be|been|being)\s+\w+(ed|en)\b", re.IGNORECASE)
FILLER_RE = re.compile(r"\b(basically|actually|simply put|in order to|as a matter of fact|it is important to note)\b", re.IGNORECASE)


def lint_script(text):
    violations = []
    parts = re.split(r"(?m)^Scene\s+(\d+):\s*$", text)
    if len(parts) < 3:
        return ["Script must contain 'Scene 1:' ... headers"], 0, 0

    total_words = 0
    total_chars = 0
    for i in range(1, len(parts), 2):
        sc_num = parts[i]
        lines = [ln.strip() for ln in parts[i + 1].strip().splitlines() if ln.strip()]
        spoken = " ".join(lines)
        total_chars += len(spoken)
        for l_idx, ln in enumerate(lines, 1):
            words = re.findall(r"[A-Za-z0-9€$%'-]+", ln)
            total_words += len(words)
            if len(words) > 25:
                violations.append(f"Scene {sc_num} line {l_idx}: {len(words)} words (> 25 limit): {ln[:70]}...")
            if PASSIVE_RE.search(ln):
                violations.append(f"Scene {sc_num} line {l_idx}: passive voice detected: '{PASSIVE_RE.search(ln).group(0)}'")
            if FILLER_RE.search(ln):
                violations.append(f"Scene {sc_num} line {l_idx}: filler phrase detected: '{FILLER_RE.search(ln).group(0)}'")
    return violations, total_words, total_chars


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 verify/ste_lint.py <narration_ste.txt>")
        sys.exit(0)
    txt = open(sys.argv[1], encoding="utf-8").read()
    violations, words, chars = lint_script(txt)
    if violations:
        print(f"FAIL ({len(violations)} STE violations):", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        sys.exit(1)
    print(f"PASS: 0 STE violations ({words} words, {chars} chars, Flash v2.5 est. {chars * 0.5:.1f} credits)")


if __name__ == "__main__":
    main()
