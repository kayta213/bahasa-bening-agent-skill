---
name: bn-slang
description: >-
  Understand Indonesian chat abbreviations, slang, Jaksel code-switching, and
  regional particles natively, and normalize noisy messages into clean text
  while protecting code blocks, URLs, paths, and quotes. Use whenever a user
  writes casual Indonesian ("yg gk bs", "bgt", "jujurly", "satset") or asks to
  decode or normalize Indonesian slang.
---

# bn-slang

Understand everyday Indonesian without asking the user to write formally, and normalize noisy chat text cleanly with `normalize.py` when passing it to downstream pipelines or LLMs.

```bash
python3 skills/bn-slang/normalize.py --text "Halo min, knp kode `fetch()` ini gk bs jalan bgt???" --explain
python3 skills/bn-slang/normalize.py draft.txt --json
```

## Core behavior for AI agents

1. **Never ask the user to translate slang into formal Indonesian.** Read `yg`, `gk`/`nggak`, `bgt`, `knp`, `gmn`, `dgn`, `sm`, `dr`, `utk`, `krn`, `tp`, `jd`, `blm`, `sdh`/`udh`, `satset`, `gercep`, `spill`, `jujurly`, `literally`, and particles (`sih`, `dong`, `nih`, `deh`, `mah`) as valid first-class input.
2. **Protect entities before normalizing.** Code blocks, inline code, URLs, Windows/POSIX file paths, `@mentions`, `#tags`, and quoted strings must never be altered by slang rules.
3. **Answer in clear, casual Indonesian (`aku/kamu`)** by default unless the user's `AGENTS.md` or task specifies formal Indonesian (`saya/Anda`) or English.
4. **Honest uncertainty:** If a regional or hyper-local slang term is genuinely ambiguous and changes the action (especially deletion, money, or permissions), ask one quick clarifying question instead of guessing.
5. **No em dashes** in Indonesian replies; use commas, periods, or parentheses.
