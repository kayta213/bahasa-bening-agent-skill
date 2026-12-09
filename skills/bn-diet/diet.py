#!/usr/bin/env python3
"""
diet.py - audit and compact AGENTS.md / CLAUDE.md / system prompt markdown
without altering code blocks, headings, or hard constraints.

Usage:
  python3 diet.py AGENTS.md
  python3 diet.py CLAUDE.md -o CLAUDE.bening.md --json
"""

import argparse
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS_ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILLS_ROOT, "bn-compress"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "bn-token"))

from compress import optimize  # noqa: E402
from tokencount import BACKEND, cost_estimate, estimate_tokens  # noqa: E402

HARD_RULE_RE = re.compile(
    r"\b(?:MUST|NEVER|DO NOT|DON'T|ALWAYS|REQUIRED|FORBIDDEN|WAJIB|DILARANG|JANGAN|SELALU|HARUS)\b"
)
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+\S")
LIST_PREFIX_RE = re.compile(r"^(\s*(?:[-*+]|\d+\.)\s+)(.+)$")


def compact_markdown(raw):
    lines = raw.splitlines()
    out_lines = []
    in_fence = False
    seen_bullets = set()
    duplicates = []
    wordy_lines = []
    preserved_hard_rules = 0
    trimmed_lines = 0

    for idx, line in enumerate(lines, 1):
        stripped = line.strip()

        if stripped.startswith("```"):
            in_fence = not in_fence
            out_lines.append(line)
            continue

        if in_fence or not stripped or HEADING_RE.match(line):
            out_lines.append(line)
            continue

        # Detect duplicate bullets (case-insensitive normalized key)
        norm_key = re.sub(r"\s+", " ", stripped.lower())
        if len(norm_key) > 12 and norm_key in seen_bullets:
            duplicates.append({"line": idx, "text": stripped})
            continue
        if len(norm_key) > 12:
            seen_bullets.add(norm_key)

        if len(stripped.split()) > 35:
            wordy_lines.append({"line": idx, "words": len(stripped.split()), "preview": stripped[:72]})

        # Preserve hard safety/constraint rules with minimal filler-only light pass
        if HARD_RULE_RE.search(line):
            preserved_hard_rules += 1
            out_lines.append(line)
            continue

        m_list = LIST_PREFIX_RE.match(line)
        if m_list:
            prefix, body = m_list.group(1), m_list.group(2)
            opt = optimize(body, mode="balanced")["optimized_text"]
            new_line = f"{prefix}{opt}" if opt else ""
        else:
            opt = optimize(stripped, mode="balanced")["optimized_text"]
            new_line = opt

        if new_line != line:
            trimmed_lines += 1
        if new_line:
            out_lines.append(new_line)

    cleaned = "\n".join(out_lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip() + "\n"

    orig_tok = estimate_tokens(raw)
    new_tok = estimate_tokens(cleaned)
    saved = orig_tok - new_tok
    pct = round((saved / orig_tok) * 100, 1) if orig_tok else 0.0
    usd_100, idr_100 = cost_estimate(saved, calls=100)

    return {
        "backend": BACKEND,
        "original_tokens": orig_tok,
        "compacted_tokens": new_tok,
        "per_turn_saved": saved,
        "saved_percent": pct,
        "per_100_turns_saved": saved * 100,
        "est_idr_saved_per_100_turns": idr_100,
        "preserved_hard_rules": preserved_hard_rules,
        "trimmed_lines": trimmed_lines,
        "duplicates_removed": duplicates,
        "wordy_lines": wordy_lines,
        "compacted_text": cleaned,
    }


def main():
    ap = argparse.ArgumentParser(description="Audit and compact AGENTS.md / CLAUDE.md files.")
    ap.add_argument("input", nargs="?", default="-", help="markdown file or - for stdin")
    ap.add_argument("-o", "--out", help="write compacted markdown to file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    if not raw.strip():
        print("empty input", file=sys.stderr)
        sys.exit(2)

    res = compact_markdown(raw)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(res["compacted_text"])

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    print(res["compacted_text"])
    print(f"\nSYSTEM PROMPT DIET REPORT  [{res['backend']}]", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    print(f"  Per turn     : {res['original_tokens']} -> {res['compacted_tokens']} tokens (saved {res['per_turn_saved']}, {res['saved_percent']}%)", file=sys.stderr)
    print(f"  Over 100 turn: {res['per_100_turns_saved']:,} tokens saved (~Rp {res['est_idr_saved_per_100_turns']:,})", file=sys.stderr)
    print(f"  Hard rules   : {res['preserved_hard_rules']} preserved intact", file=sys.stderr)
    print(f"  Trimmed lines: {res['trimmed_lines']} | Duplicates removed: {len(res['duplicates_removed'])}", file=sys.stderr)
    if res["wordy_lines"]:
        print("  Wordy lines (>35 words):", file=sys.stderr)
        for w in res["wordy_lines"][:5]:
            print(f"    - line {w['line']} ({w['words']}w): {w['preview']}...", file=sys.stderr)


if __name__ == "__main__":
    main()
