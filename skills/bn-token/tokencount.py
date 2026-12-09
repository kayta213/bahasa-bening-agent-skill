#!/usr/bin/env python3
"""
tokencount.py - measure tokens and compare token efficiency between two texts.

Uses `tiktoken` (o200k_base) when installed, or falls back cleanly to a
calibrated zero-dependency subword estimator (labeled `heuristic`).

Usage:
  python3 tokencount.py --text "Jelaskan kenapa fetch() gagal."
  python3 tokencount.py --a "Halo AI, tolong bantu saya..." --b "Jelaskan kode ini."
  python3 tokencount.py --compare old.txt new.txt --json
"""

import argparse
import json
import math
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    import tiktoken  # optional
    _ENC = tiktoken.get_encoding("o200k_base")
    BACKEND = "tiktoken:o200k_base"
except Exception:
    _ENC = None
    BACKEND = "heuristic"

CHUNK_RE = re.compile(r"[A-Za-z0-9_]+|[^\sA-Za-z0-9_]")
COMMON_ID_PREFIXES = ("meng", "meny", "mem", "men", "peng", "peny", "ber", "per", "ter", "di", "ke", "se")
COMMON_ID_SUFFIXES = ("nya", "kan", "lah", "kah", "an", "i")


def estimate_tokens(text):
    """Count tokens using tiktoken if available, else a BPE-style heuristic."""
    if not text:
        return 0
    if _ENC is not None:
        return len(_ENC.encode(text))

    total = 0
    for chunk in CHUNK_RE.findall(text):
        if not chunk[0].isalnum():
            total += 1
            continue
        if chunk.isdigit():
            total += max(1, math.ceil(len(chunk) / 3))
            continue
        n = len(chunk)
        low = chunk.lower()
        # Indonesian affixed words frequently split into prefix + root + suffix subwords in BPE.
        affix_splits = 0
        if n >= 7 and low.startswith(COMMON_ID_PREFIXES):
            affix_splits += 1
        if n >= 7 and low.endswith(COMMON_ID_SUFFIXES):
            affix_splits += 1
        subwords = max(1, math.ceil(n / 4.2))
        total += max(subwords, 1 + affix_splits)
    return total


def cost_estimate(tokens, rate_usd_per_1m=3.0, calls=1000, usd_to_idr=16000):
    usd = (tokens * calls / 1_000_000) * rate_usd_per_1m
    idr = round(usd * usd_to_idr)
    return round(usd, 4), idr


def compare_texts(text_a, text_b, rate_usd=3.0):
    tok_a = estimate_tokens(text_a)
    tok_b = estimate_tokens(text_b)
    saved = tok_a - tok_b
    pct = round((saved / tok_a) * 100, 1) if tok_a else 0.0
    usd_saved, idr_saved = cost_estimate(saved, rate_usd_per_1m=rate_usd)
    return {
        "backend": BACKEND,
        "a_chars": len(text_a),
        "b_chars": len(text_b),
        "a_tokens": tok_a,
        "b_tokens": tok_b,
        "tokens_saved": saved,
        "saved_percent": pct,
        "est_usd_saved_per_1k_calls": usd_saved,
        "est_idr_saved_per_1k_calls": idr_saved,
        "rate_usd_per_1m": rate_usd,
    }


def main():
    ap = argparse.ArgumentParser(description="Measure tokens and compare prompt efficiency.")
    ap.add_argument("input", nargs="?", default="-", help="file or - for stdin")
    ap.add_argument("--text", help="single inline text to measure")
    ap.add_argument("--compare", nargs=2, metavar=("FILE_A", "FILE_B"), help="compare two files")
    ap.add_argument("--a", help="first inline text to compare")
    ap.add_argument("--b", help="second inline text to compare")
    ap.add_argument("--rate-usd", type=float, default=3.0, help="USD per 1M input tokens (default 3.0)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.compare or (args.a is not None and args.b is not None):
        if args.compare:
            txt_a = open(args.compare[0], encoding="utf-8").read()
            txt_b = open(args.compare[1], encoding="utf-8").read()
        else:
            txt_a, txt_b = args.a, args.b
        res = compare_texts(txt_a, txt_b, rate_usd=args.rate_usd)
        if args.json:
            print(json.dumps(res, indent=2))
            return
        print(f"\nTOKEN COMPARISON  [{res['backend']}]")
        print("=" * 60)
        print(f"  Version A     : {res['a_tokens']} tokens ({res['a_chars']} chars)")
        print(f"  Version B     : {res['b_tokens']} tokens ({res['b_chars']} chars)")
        print(f"  Saved         : {res['tokens_saved']} tokens ({res['saved_percent']}%)")
        print(f"  Per 1k calls  : ~${res['est_usd_saved_per_1k_calls']:.4f} (~Rp {res['est_idr_saved_per_1k_calls']:,}) at ${res['rate_usd_per_1m']}/1M\n")
        return

    raw = args.text if args.text is not None else (
        sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    )
    toks = estimate_tokens(raw)
    usd, idr = cost_estimate(toks, rate_usd_per_1m=args.rate_usd)
    payload = {
        "backend": BACKEND,
        "chars": len(raw),
        "words": len(raw.split()),
        "tokens": toks,
        "est_usd_per_1k_calls": usd,
        "est_idr_per_1k_calls": idr,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"[{BACKEND}] {toks} tokens | {payload['words']} words | {payload['chars']} chars | ~Rp {idr:,} / 1k calls")


if __name__ == "__main__":
    main()
