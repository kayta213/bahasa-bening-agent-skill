# Bahasa Bening Agent Skill

Six AI agent skills and five zero-dependency Python CLI tools so any coding or chat agent natively understands Indonesian slang, chat abbreviations, and Jaksel code-switching while cutting wasted prompt and system-prompt tokens.

Free, MIT License, no signup, no API key, no external dependencies.

## Why this exists

Indonesian users rarely write formal KBBI prose to an AI agent. They type `knp kode fetch() ini gk bs jalan bgt??` or mix English and Indonesian (`basically gw prefer endpoint ini which is lebih make sense`). At the same time, Indonesian prompts and `AGENTS.md` files often burn 20% to 40% extra tokens on polite preambles, bureaucratic phrases (`dengan menggunakan`, `melakukan pengecekan terhadap`), and repeated filler.

This skill pack solves both sides:
1. **Native comprehension (`bn-slang`):** Agents read abbreviations, gaul, regional particles, and Jaksel terms directly without asking users to rephrase, while `normalize.py` cleans noisy chat text without touching code blocks, URLs, or Windows/POSIX paths.
2. **Token efficiency (`bn-compress`, `bn-diet`, `bn-token`, `bn-rules`):** Strip boilerplate in prompts and per-turn `AGENTS.md` / `CLAUDE.md` files while preserving hard constraints (`MUST`, `NEVER`, `WAJIB`, `DILARANG`).
3. **Safety guard (`bn-guard`):** Catch prompts that should NOT be shortened further because they contain unanchored pronouns (`hapus itu skrg`) or high-risk actions.

## Install

### Antigravity

Copy this repo into `~/.gemini/config/plugins/bahasa-bening-agent` (or clone directly):

```bash
git clone https://github.com/kayta213/bahasa-bening-agent-skill.git ~/.gemini/config/plugins/bahasa-bening-agent
```

### Claude Code

```bash
git clone https://github.com/kayta213/bahasa-bening-agent-skill.git
cp -r bahasa-bening-agent-skill/skills/bn-* ~/.claude/skills/
```

### Any AI agent (`AGENTS.md` / `CLAUDE.md`)

Paste the ~150-token rule block from [`templates/bening-rules.md`](templates/bening-rules.md) into your project's `AGENTS.md` or `CLAUDE.md`.

## The six skills

| Command | Purpose | Local CLI Tool |
| :--- | :--- | :--- |
| `/bn-slang` | Understand Indonesian slang/abbreviations natively and normalize noisy chat safely | [`skills/bn-slang/normalize.py`](skills/bn-slang/normalize.py) (`slang_dict.json`, 150+ entries) |
| `/bn-compress` | Compress bloated Indonesian prompts (`light`, `balanced`, `aggressive`) | [`skills/bn-compress/compress.py`](skills/bn-compress/compress.py) (`fillers.json`, `synonyms.json`) |
| `/bn-token` | Count tokens and compare efficiency + estimated USD/IDR cost per 1,000 calls | [`skills/bn-token/tokencount.py`](skills/bn-token/tokencount.py) |
| `/bn-diet` | Audit and trim bloated `AGENTS.md` / `CLAUDE.md` without dropping hard constraints | [`skills/bn-diet/diet.py`](skills/bn-diet/diet.py) |
| `/bn-guard` | Flag ambiguous pronouns and high-stakes prompts before compressing or acting | [`skills/bn-guard/guard.py`](skills/bn-guard/guard.py) |
| `/bn-rules` | Install or customize compact Bahasa Bening rules into a repository | [`templates/bening-rules.md`](templates/bening-rules.md) |

## Real CLI & benchmark outputs

### 1. Compression (`compress.py`)

```bash
python3 skills/bn-compress/compress.py --text "Halo AI, sebenarnya menurut saya pribadi tolong bantu saya jelaskan kenapa kode `fetch_data()` ini gk bs jalan bgt???" --mode balanced --stats
```

```text
Jelaskan kenapa kode `fetch_data()` ini tidak bisa jalan sangat?

COMPRESSION STATS  [balanced | heuristic]
----------------------------------------------------------
  Tokens   : 37 -> 21 (saved 16, 43.2%)
  Entities : 1 protected
  Slang    : 3 mapped
  Fills/Syn: 3 applied
```

### 2. Safety & ambiguity guard (`guard.py`)

```bash
python3 skills/bn-guard/guard.py --text "hapus itu skrg"
```

```text
SAFETY & AMBIGUITY GUARD  ->  HIGH_RISK
========================================================
  Words   : 3 total (1 content)
  Anchors : none
  [WARN] UNDER_SPECIFIED: Only 1 content word(s) and no file/code/URL anchor.
         Fix: Name the exact file, function, target, or desired output format.
  [WARN] BARE_PRONOUN: Unanchored pronoun(s): itu.
         Fix: Replace 'ini/itu/tadi' with the concrete file path, symbol, or topic.
  [RISK] HIGH_STAKES: High-stakes/irreversible term(s): hapus.
         Fix: Do NOT compress away constraints; confirm exact scope/target before acting.
```

### 3. Benchmark (`benchmarks/run_benchmark.py`)

Measured across 12 Indonesian, slang, Jaksel, and code-mixed prompts in [`benchmarks/sample_prompts.jsonl`](benchmarks/sample_prompts.jsonl):

```text
BAHASA BENING BENCHMARK  |  12 prompts  |  backend: heuristic
| Mode | Tokens Before | Tokens After | Saved | Savings |
| :--- | ---: | ---: | ---: | ---: |
| `light` | 540 | 555 | -15 | -2.8% |
| `balanced` | 540 | 441 | 99 | 18.3% |
| `aggressive` | 540 | 437 | 103 | 19.1% |
```

Note: `light` mode intentionally expands short abbreviations (`gk bs` -> `tidak bisa`) to maximize clarity rather than compressing; `balanced` and `aggressive` cut filler and bureaucratic phrasing to save tokens. If `tiktoken` is installed locally, `tokencount.py` switches automatically from `heuristic` to `tiktoken:o200k_base`.

## Running tests locally

```bash
python -m compileall -q skills benchmarks tests
python -m unittest discover -s tests -v
python benchmarks/run_benchmark.py
```

## Honest limits

- **Heuristic token counter by default.** When `tiktoken` is not installed, `tokencount.py` uses a calibrated subword estimator labeled `heuristic`. Treat percentages as directional measurements, not exact provider invoices.
- **No external API calls.** Everything runs locally on your machine with zero network requests.
- **Protected entities stay untouched.** Code blocks, inline code, URLs, Windows/POSIX file paths, `@mentions`, `#tags`, and quoted strings are locked before any text rule runs.

## Related repositories (Alkhaya Suite)

- [`alkhayaadity/Bahasabening`](https://github.com/alkhayaadity/Bahasabening) (Python library & middleware package for Bahasa Bening)
- [`kayta213/tiktok-agent-skill`](https://github.com/kayta213/tiktok-agent-skill) (13 TikTok skills, `tt-*`)
- [`kayta213/youtube-agent-skill`](https://github.com/kayta213/youtube-agent-skill) (13 YouTube skills, `yt-*`)
- [`kayta213/facebook-agent-skill`](https://github.com/kayta213/facebook-agent-skill) (13 Facebook skills, `fb-*`)
- [`kayta213/threads-agent-skill`](https://github.com/kayta213/threads-agent-skill) (12 Meta Threads skills, `th-*`)

Maintained by **Alkhaya** ([github.com/kayta213](https://github.com/kayta213) | [lynk.id/al_zy](https://lynk.id/al_zy)).

## License

MIT License. See [LICENSE](LICENSE).
