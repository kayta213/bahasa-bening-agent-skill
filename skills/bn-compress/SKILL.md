---
name: bn-compress
description: >-
  Compress verbose Indonesian and mixed-language prompts into high-signal,
  token-efficient prompts using three modes (light, balanced, aggressive) while
  protecting code, URLs, file paths, and quotes. Use when the user asks "peras
  prompt ini", "hemat token", "ringkas prompt", or wants to cut prompt token
  waste locally.
---

# bn-compress

Turn bloated Indonesian prompts into crisp, token-saving prompts without losing technical precision.

```bash
python3 skills/bn-compress/compress.py --text "Halo AI, sebenarnya menurut saya pribadi tolong bantu saya jelaskan kenapa kode `fetch()` ini gk bs jalan dengan menggunakan pendekatan yang rinci dan mendalam terima kasih banyak." --mode balanced --stats
python3 skills/bn-compress/compress.py prompt.txt --mode aggressive --json
```

## Modes

1. `light`: Protects code/URLs/paths, strips noise (elongation, repeated punctuation, invisible chars), and normalizes chat slang into clear standard Indonesian. Preserves polite framing.
2. `balanced` (default): Runs `light`, strips verbose Indonesian/English filler openers, hedges, and closers (`fillers.json`), and replaces multi-token bureaucratic phrases with shorter equivalents (`synonyms.json`).
3. `aggressive`: Runs `balanced` plus trims softeners (`tolong`, `mohon`, `coba`, `tersebut`) and redundant connectives for maximum token savings in automated loops.

## Safety rule

Run `bn-guard` (`skills/bn-guard/guard.py`) after `aggressive` compression if the task involves deletion, money, legal/medical topics, or ambiguous pronouns.
