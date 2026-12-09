---
name: bn-guard
description: >-
  Check when a short or compressed Indonesian prompt should NOT be shortened
  further because it introduces ambiguity, missing targets, or high-stakes risk
  (deletion, finance, legal, medical, credentials). Use before acting on tiny
  prompts or after aggressive prompt compression.
---

# bn-guard

Saving tokens only helps if the agent still does the **right** thing on the first try. A short prompt that triggers a wrong edit or risky deletion costs more retries than it saves.

```bash
python3 skills/bn-guard/guard.py --text "hapus itu skrg"
python3 skills/bn-guard/guard.py prompt.txt --json
```

## When NOT to shorten

1. **Bare pronouns without referents** (`ini`, `itu`, `tadi`, `dia`) and no file path, backtick code, URL, or concrete noun.
2. **Destructive or irreversible commands** (`hapus`, `delete`, `rm -rf`, `DROP TABLE`, `production`, `deploy`).
3. **High-stakes advice or transactions** (money/transfers, legal contracts, tax, medical dosing, passwords/API keys).
4. **Under-specified prompts** (`< 4` content words with no clear object or output shape).

If `guard.py` returns `CLARIFY` or `HIGH_RISK`, ask one focused clarifying question in Indonesian before executing.
