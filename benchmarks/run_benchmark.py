#!/usr/bin/env python3
"""
run_benchmark.py - benchmark Indonesian prompt token savings across light,
balanced, and aggressive modes using benchmarks/sample_prompts.jsonl.

Usage:
  python3 benchmarks/run_benchmark.py
  python3 benchmarks/run_benchmark.py --json
"""

import argparse
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
SAMPLE_PATH = os.path.join(HERE, "sample_prompts.jsonl")

sys.path.insert(0, os.path.join(REPO_ROOT, "skills", "bn-compress"))
sys.path.insert(0, os.path.join(REPO_ROOT, "skills", "bn-token"))

from compress import optimize  # noqa: E402
from tokencount import BACKEND  # noqa: E402


def load_samples(path=SAMPLE_PATH):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def run(samples):
    summary = []
    for mode in ("light", "balanced", "aggressive"):
        orig_total = 0
        opt_total = 0
        for row in samples:
            res = optimize(row["text"], mode=mode)
            orig_total += res["original_tokens"]
            opt_total += res["optimized_tokens"]
        saved = orig_total - opt_total
        pct = round((saved / orig_total) * 100, 1) if orig_total else 0.0
        summary.append({
            "mode": mode,
            "original_tokens": orig_total,
            "optimized_tokens": opt_total,
            "tokens_saved": saved,
            "saved_percent": pct,
        })
    return {
        "samples": len(samples),
        "backend": BACKEND,
        "modes": summary,
    }


def main():
    ap = argparse.ArgumentParser(description="Run Bahasa Bening token-savings benchmark.")
    ap.add_argument("--dataset", default=SAMPLE_PATH, help="path to JSONL prompt file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    samples = load_samples(args.dataset)
    report = run(samples)
    if args.json:
        print(json.dumps(report, indent=2))
        return

    print(f"\nBAHASA BENING BENCHMARK  |  {report['samples']} prompts  |  backend: {report['backend']}")
    print("| Mode | Tokens Before | Tokens After | Saved | Savings |")
    print("| :--- | ---: | ---: | ---: | ---: |")
    for m in report["modes"]:
        print(f"| `{m['mode']}` | {m['original_tokens']} | {m['optimized_tokens']} | {m['tokens_saved']} | {m['saved_percent']}% |")
    print("")


if __name__ == "__main__":
    main()
