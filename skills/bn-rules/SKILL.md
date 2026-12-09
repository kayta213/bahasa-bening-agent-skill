---
name: bn-rules
description: >-
  Install or customize compact Bahasa Bening instructions in a project's
  AGENTS.md or CLAUDE.md so any AI coding/chat agent understands Indonesian
  slang natively and avoids verbose, token-wasting replies. Use when setting up
  a new repo or configuring an AI agent for Indonesian users.
---

# bn-rules

Configure any project's `AGENTS.md` or `CLAUDE.md` in one step using [templates/bening-rules.md](../../templates/bening-rules.md).

## Workflow

1. Check whether the workspace already has `AGENTS.md`, `CLAUDE.md`, or `.agents/rules/`.
2. If one exists:
   - Run `python3 skills/bn-diet/diet.py <file>` first to measure current token overhead and spot bloated boilerplate.
   - Merge the compact **Komunikasi & Hemat Token (Bahasa Bening)** block from `templates/bening-rules.md` (~150 tokens) without removing existing project safety/build rules.
3. If none exists, create `AGENTS.md` (or `CLAUDE.md` if requested) with the compact block plus any repo-specific commands.
4. Show the user the exact token count (`bn-token/tokencount.py`) added/saved.
