#!/usr/bin/env python3
"""
guard.py - flag prompts that are too ambiguous or risky to compress further
("Kapan TIDAK boleh disingkat?").

Usage:
  python3 guard.py --text "hapus itu skrg"
  python3 guard.py prompt.txt --json
"""

import argparse
import json
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BARE_PRONOUN_RE = re.compile(r"\b(?:ini|itu|tadi|tersebut|dia|mereka|this|that|it|them)\b", re.IGNORECASE)
CONCRETE_ANCHOR_RE = re.compile(
    r"`[^`\n]+`|https?://\S+|[A-Za-z]:\\[^\s]+|[\w.\-]+\.(?:py|js|ts|tsx|json|md|sql|sh|yml|yaml|env|csv)\b|\b(?:Rp|USD|\$)\s?\d|\b\d{2,}\b",
    re.IGNORECASE,
)
HIGH_RISK_RE = re.compile(
    r"\b(?:rm\s+-rf|drop\s+table|truncate\s+table|hapus|delete|destroy|format|reset|overwrite|"
    r"transfer|bayar|kirim\s+uang|rekening|pajak|kontrak|hukum|medis|diagnosa|obat|dosis|"
    r"password|api\s*key|secret|token|credential|prod|production)\b",
    re.IGNORECASE,
)
STOPWORDS = {
    "yg", "yang", "di", "ke", "dr", "dari", "utk", "untuk", "dgn", "dengan", "sm", "sama",
    "ini", "itu", "nya", "sih", "dong", "nih", "deh", "lah", "kah", "mah", "kok", "ya",
    "tolong", "mohon", "coba", "bisa", "bs", "aja", "saja", "skrg", "sekarang", "cepat",
    "gk", "ga", "gak", "nggak", "tidak", "tdk", "the", "a", "an", "to", "in", "on", "for",
}


def inspect_prompt(text):
    stripped = text.strip()
    words = re.findall(r"[A-Za-z0-9_./\\:-]+", stripped)
    content_words = [w for w in words if w.lower() not in STOPWORDS]
    anchors = CONCRETE_ANCHOR_RE.findall(stripped)
    risks = sorted({m.lower() for m in HIGH_RISK_RE.findall(stripped)})
    pronouns = sorted({m.lower() for m in BARE_PRONOUN_RE.findall(stripped)})

    flags = []
    if len(content_words) < 4 and not anchors:
        flags.append({
            "code": "UNDER_SPECIFIED",
            "severity": "WARN",
            "detail": f"Only {len(content_words)} content word(s) and no file/code/URL anchor.",
            "fix": "Name the exact file, function, target, or desired output format.",
        })
    if pronouns and not anchors:
        flags.append({
            "code": "BARE_PRONOUN",
            "severity": "WARN",
            "detail": f"Unanchored pronoun(s): {', '.join(pronouns)}.",
            "fix": "Replace 'ini/itu/tadi' with the concrete file path, symbol, or topic.",
        })
    if risks:
        flags.append({
            "code": "HIGH_STAKES",
            "severity": "RISK",
            "detail": f"High-stakes/irreversible term(s): {', '.join(risks)}.",
            "fix": "Do NOT compress away constraints; confirm exact scope/target before acting.",
        })

    if any(f["severity"] == "RISK" for f in flags) and (not anchors or len(content_words) < 6):
        verdict = "HIGH_RISK"
    elif flags:
        verdict = "CLARIFY"
    else:
        verdict = "SAFE"

    return {
        "verdict": verdict,
        "total_words": len(words),
        "content_words": len(content_words),
        "concrete_anchors": anchors,
        "flags": flags,
    }


def main():
    ap = argparse.ArgumentParser(description="Check if a prompt is too ambiguous or risky to compress.")
    ap.add_argument("input", nargs="?", default="-", help="prompt file or - for stdin")
    ap.add_argument("--text", help="inline prompt text")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = args.text if args.text is not None else (
        sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    )
    if not raw.strip():
        print("nothing to guard", file=sys.stderr)
        sys.exit(2)

    res = inspect_prompt(raw)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"\nSAFETY & AMBIGUITY GUARD  ->  {res['verdict']}")
        print("=" * 56)
        print(f"  Words   : {res['total_words']} total ({res['content_words']} content)")
        print(f"  Anchors : {', '.join(res['concrete_anchors']) if res['concrete_anchors'] else 'none'}")
        if res["flags"]:
            for f in res["flags"]:
                print(f"  [{f['severity']}] {f['code']}: {f['detail']}")
                print(f"         Fix: {f['fix']}")
        else:
            print("  Clean: prompt has clear action and concrete target.")
        print("")

    sys.exit(0 if res["verdict"] == "SAFE" else 1)


if __name__ == "__main__":
    main()
