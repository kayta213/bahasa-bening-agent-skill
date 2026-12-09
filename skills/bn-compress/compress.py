#!/usr/bin/env python3
"""
compress.py - 3-layer Indonesian prompt optimizer (Entity Protector -> Slang
Normalizer -> Token-Aware Compressor).

Usage:
  python3 compress.py --text "Halo AI, tolong bantu saya..." --mode balanced --stats
  python3 compress.py prompt.txt --mode aggressive --json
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
FILLERS_PATH = os.path.join(HERE, "fillers.json")
SYNONYMS_PATH = os.path.join(HERE, "synonyms.json")

sys.path.insert(0, os.path.join(SKILLS_ROOT, "bn-slang"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "bn-token"))

from normalize import apply_slang, clean_noise, load_dict, protect_entities, restore_entities  # noqa: E402
from tokencount import BACKEND, estimate_tokens  # noqa: E402


def load_rules():
    with open(FILLERS_PATH, encoding="utf-8") as fh:
        fillers = json.load(fh)["fillers"]
    with open(SYNONYMS_PATH, encoding="utf-8") as fh:
        synonyms = json.load(fh)["synonyms"]
    return fillers, synonyms


def _levels_for(mode):
    if mode == "light":
        return {"light"}
    if mode == "balanced":
        return {"light", "balanced"}
    return {"light", "balanced", "aggressive"}


def _replace_list(text, rules, active_levels, kind):
    hits = []
    ordered = sorted(
        [r for r in rules if r["level"] in active_levels],
        key=lambda r: len(r["find"]),
        reverse=True,
    )
    out = text
    for rule in ordered:
        find = rule["find"]
        repl = rule["replace"]
        pat = re.compile(r"\b" + re.escape(find).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        matches = pat.findall(out)
        if not matches:
            continue

        def _sub(m, r_txt=repl):
            if not r_txt:
                return ""
            src = m.group(0)
            if src[0].isupper() and r_txt[0].islower():
                return r_txt[0].upper() + r_txt[1:]
            return r_txt

        out = pat.sub(_sub, out)
        hits.append({"kind": kind, "find": find, "replace": repl or "(deleted)", "count": len(matches)})
    return out, hits


def _tidy_text(text):
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"(?m)^[ \t]*(?:[,.;:]+[ \t]*)+", "", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*([,.;:!?])", r"\1", text)
    text = re.sub(r"(?m)^[ \t]+|[ \t]+$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Capitalize start of string and sentences if original began uppercase
    text = re.sub(r"(^|(?<=[.!?]\s)|(?<=\n))([a-z])", lambda m: m.group(1) + m.group(2).upper(), text)
    return text.strip()


def optimize(text, mode="balanced"):
    slang_entries = load_dict()
    fillers, synonyms = load_rules()
    active_levels = _levels_for(mode)

    # Layer 1: Protect entities (code, URLs, paths, quotes, mentions, hashtags)
    masked, stashed = protect_entities(text)

    # Layer 2: Clean typing noise & normalize Indonesian slang/abbreviations
    cleaned, noise_changes = clean_noise(masked)
    normalized, slang_hits = apply_slang(cleaned, slang_entries, drop_particles=True)

    # Layer 3: Token-aware compression (fillers + concise synonyms)
    compressed, filler_hits = _replace_list(normalized, fillers, active_levels, "filler")
    compressed, syn_hits = _replace_list(compressed, synonyms, active_levels, "synonym")
    if mode == "aggressive":
        # Strip polite trailing clauses or redundant parenthetical remarks
        compressed = re.sub(r"\([^()\n]{1,60}\)", "", compressed)
        compressed = re.sub(r"(?i)\b(?:terima kasih|makasih|thanks)\b[!.]*", "", compressed)

    compressed = _tidy_text(compressed)
    final_text = restore_entities(compressed, stashed)

    orig_tok = estimate_tokens(text)
    opt_tok = estimate_tokens(final_text)
    saved = orig_tok - opt_tok
    pct = round((saved / orig_tok) * 100, 1) if orig_tok else 0.0

    return {
        "mode": mode,
        "backend": BACKEND,
        "original_text": text,
        "optimized_text": final_text,
        "original_tokens": orig_tok,
        "optimized_tokens": opt_tok,
        "tokens_saved": saved,
        "saved_percent": pct,
        "protected_entities": len(stashed),
        "noise_changes": noise_changes,
        "slang_count": len(slang_hits),
        "compress_hits": filler_hits + syn_hits,
    }


def main():
    ap = argparse.ArgumentParser(description="Optimize Indonesian prompts for comprehension and token savings.")
    ap.add_argument("input", nargs="?", default="-", help="input file or - for stdin")
    ap.add_argument("--text", help="inline prompt text")
    ap.add_argument("--mode", choices=["light", "balanced", "aggressive"], default="balanced")
    ap.add_argument("--stats", action="store_true", help="print token delta and rule hits")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = args.text if args.text is not None else (
        sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    )
    if not raw.strip():
        print("nothing to optimize", file=sys.stderr)
        sys.exit(2)

    res = optimize(raw, mode=args.mode)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    print(res["optimized_text"])
    if args.stats:
        print(f"\nCOMPRESSION STATS  [{res['mode']} | {res['backend']}]", file=sys.stderr)
        print("-" * 58, file=sys.stderr)
        print(f"  Tokens   : {res['original_tokens']} -> {res['optimized_tokens']} (saved {res['tokens_saved']}, {res['saved_percent']}%)", file=sys.stderr)
        print(f"  Entities : {res['protected_entities']} protected", file=sys.stderr)
        print(f"  Slang    : {res['slang_count']} mapped", file=sys.stderr)
        print(f"  Fills/Syn: {len(res['compress_hits'])} applied", file=sys.stderr)


if __name__ == "__main__":
    main()
