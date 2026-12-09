---
name: bn-diet
description: >-
  Audit and trim bloated AGENTS.md, CLAUDE.md, or system prompts to cut
  per-turn token overhead without dropping hard rules, code blocks, or safety
  constraints. Use when the user asks "rampingkan AGENTS.md", "hemat token
  system prompt", "audit CLAUDE.md", or complains an agent eats too many tokens
  every turn.
---

# bn-diet

System prompts and `AGENTS.md` / `CLAUDE.md` files are loaded on **every single turn**. Trimming 200 bloated tokens saves 20,000 tokens over 100 turns.

```bash
python3 skills/bn-diet/diet.py AGENTS.md
python3 skills/bn-diet/diet.py CLAUDE.md -o CLAUDE.bening.md --json
```

## What `diet.py` protects vs trims

1. **Always kept intact:** Fenced code blocks, markdown headings, URLs/paths/identifiers, and any line containing hard constraint keywords (`MUST`, `NEVER`, `DO NOT`, `ALWAYS`, `WAJIB`, `DILARANG`, `JANGAN`, `SELALU`).
2. **Automatically trimmed:** Conversational filler lines, bloated multi-word Indonesian phrases (`dengan menggunakan` -> `pakai`, `melakukan pengecekan terhadap` -> `cek`), and exact duplicate lines.
3. **Flagged for manual review:** Wordy bullets over 35 words that may hide two separate rules.

After trimming, inspect the diff before overwriting the user's `AGENTS.md` / `CLAUDE.md`.
