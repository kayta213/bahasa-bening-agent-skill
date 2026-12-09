---
name: bn-token
description: >-
  Measure token count and compare token efficiency across formal Indonesian,
  slang, English, and Bahasa Bening drafts with USD and IDR cost estimates.
  Use when the user asks "berapa token ini", "bandingkan token", "lebih hemat
  mana", or wants to benchmark prompt efficiency locally.
---

# bn-token

Measure token count offline and compare two versions side-by-side (`--compare` or `--a` / `--b`).

```bash
python3 skills/bn-token/tokencount.py --text "Tolong bantu saya jelaskan kode ini ya."
python3 skills/bn-token/tokencount.py --a "Halo AI, sebenarnya menurut saya pribadi tolong jelasin..." --b "Jelaskan kenapa kode ini gagal."
python3 skills/bn-token/tokencount.py --compare prompt_lama.txt prompt_bening.txt --json
```

## Honesty rules

1. Always state whether the count came from `tiktoken:o200k_base` (exact OpenAI BPE) or the built-in `heuristic` estimator (zero-dependency fallback). Never present heuristic numbers as exact Claude/OpenAI billing figures.
2. When comparing costs, show both the token delta (`% saved`) and transparent assumptions (`--rate-usd`, default `$3.00` per 1M input tokens, `1 USD = Rp 16.000`).
3. To optimize a bloated prompt after measuring, run `bn-compress` (`compress.py`) or `bn-diet` (`diet.py`).
