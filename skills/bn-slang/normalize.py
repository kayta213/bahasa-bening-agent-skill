#!/usr/bin/env python3
"""
normalize.py - decode and normalize Indonesian chat slang, abbreviations,
and noisy typing while strictly protecting code blocks, URLs, file paths,
and quoted literals.

Usage:
  python3 normalize.py --text "Halo min, knp `fetch()` gk bs jalan bgt???"
  python3 normalize.py draft.txt --explain
  python3 normalize.py draft.txt --json
"""

import argparse
import json
import os
import re
import sys
import unicodedata

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(HERE, "slang_dict.json")

# Protect entities in priority order before any rewrite touches text.
PROTECT_RE = re.compile(
    r"```[\s\S]*?```"
    r"|`[^`\n]+`"
    r"|https?://\S+"
    r"|[A-Za-z]:\\(?:[^\s\\\"']+\\)*[^\s\\\"']*"
    r"|(?:(?<=\s)|^)/(?:[\w.\-]+/)+[\w.\-]*"
    r"|\"[^\"\n]+\""
    r"|@[A-Za-z0-9_.]+"
    r"|#[A-Za-z0-9_]+"
)
ELONGATED_RE = re.compile(r"([A-Za-z])\1{2,}")
LAUGH_RE = re.compile(r"(?i)\b(?:wk){2,}[wk]*\b|\b(?:ha){3,}h?\b")
PUNCT_REPEAT_RE = re.compile(r"([!?])\1+")
MIXED_PUNCT_RE = re.compile(r"[!?]{2,}")


def load_dict(path=DICT_PATH):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data["entries"]


def protect_entities(text):
    stashed = []

    def _stash(match):
        stashed.append(match.group(0))
        return f"\x00ENT{len(stashed) - 1}\x00"

    return PROTECT_RE.sub(_stash, text), stashed


def restore_entities(text, stashed):
    for i, val in enumerate(stashed):
        text = text.replace(f"\x00ENT{i}\x00", val)
    return text


def strip_invisible(text):
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def clean_noise(text):
    changes = []
    cleaned = strip_invisible(text)
    if cleaned != text:
        changes.append({"type": "invisible", "count": len(text) - len(cleaned)})

    def _laugh(m):
        changes.append({"type": "laughter", "from": m.group(0), "to": ""})
        return ""

    cleaned = LAUGH_RE.sub(_laugh, cleaned)

    def _elong(m):
        word_char = m.group(1)
        changes.append({"type": "elongation", "from": m.group(0), "to": word_char})
        return word_char

    cleaned = ELONGATED_RE.sub(_elong, cleaned)

    if MIXED_PUNCT_RE.search(cleaned):
        cleaned = PUNCT_REPEAT_RE.sub(r"\1", cleaned)
        cleaned = re.sub(r"\?+!+|!+\?+", "?", cleaned)
        changes.append({"type": "punctuation", "to": "condensed"})
    return cleaned, changes


def _match_case(src, repl):
    if not repl:
        return ""
    if src[0].isupper() and repl[0].islower():
        return repl[0].upper() + repl[1:]
    return repl


def apply_slang(text, entries, drop_particles=True):
    hits = []
    ordered = sorted(entries, key=lambda e: len(e["term"]), reverse=True)
    out = text
    for entry in ordered:
        term = entry["term"]
        meaning = entry["meaning"]
        if not meaning and not drop_particles:
            continue
        pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        matches = pattern.findall(out)
        if not matches:
            continue
        # Skip single word if already identical to meaning (e.g. "aku" -> "aku")
        if term.lower() == meaning.lower():
            continue
        out = pattern.sub(lambda m: _match_case(m.group(0), meaning), out)
        hits.append({
            "term": term,
            "meaning": meaning or "(dropped)",
            "category": entry["category"],
            "count": len(matches),
        })

    # Tidy spacing left by dropped particles
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r"(?m)^[ \t]+|[ \t]+$", "", out)
    return out, hits


def normalize_text(text, entries=None, drop_particles=True):
    if entries is None:
        entries = load_dict()
    masked, stashed = protect_entities(text)
    cleaned, noise_changes = clean_noise(masked)
    normalized, slang_hits = apply_slang(cleaned, entries, drop_particles=drop_particles)
    final_text = restore_entities(normalized, stashed).strip()
    return {
        "original": text,
        "normalized": final_text,
        "protected_entities": len(stashed),
        "noise_changes": noise_changes,
        "slang_hits": slang_hits,
    }


def main():
    ap = argparse.ArgumentParser(description="Normalize Indonesian chat slang safely.")
    ap.add_argument("input", nargs="?", default="-", help="input file or - for stdin")
    ap.add_argument("--text", help="inline text to normalize")
    ap.add_argument("--keep-particles", action="store_true", help="keep filler particles like sih/dong")
    ap.add_argument("--explain", action="store_true", help="print replacement breakdown")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = args.text if args.text is not None else (
        sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    )
    if not raw.strip():
        print("nothing to normalize", file=sys.stderr)
        sys.exit(2)

    result = normalize_text(raw, drop_particles=not args.keep_particles)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print(result["normalized"])
    if args.explain:
        print("\nNORMALIZE BREAKDOWN", file=sys.stderr)
        print("-" * 52, file=sys.stderr)
        print(f"  protected entities : {result['protected_entities']}", file=sys.stderr)
        print(f"  slang mapped       : {len(result['slang_hits'])}", file=sys.stderr)
        for h in result["slang_hits"]:
            print(f"    - {h['term']} -> {h['meaning']} [{h['category']}] ({h['count']}x)", file=sys.stderr)


if __name__ == "__main__":
    main()
