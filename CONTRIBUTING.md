# Contributing to bahasa-bening-agent-skill

Contributions that help AI agents read real Indonesian language faster and waste fewer tokens are welcome.

## What helps most

- Add real chat abbreviations, slang, Jaksel code-switching, or regional particles to `skills/bn-slang/slang_dict.json` with a clear `canonical`, `meaning`, and `category`.
- Add verbose Indonesian boilerplate phrases to `skills/bn-compress/fillers.json` or multi-token phrase reductions to `skills/bn-compress/synonyms.json`.
- Add ambiguous or high-risk prompt edge cases to `skills/bn-guard/guard.py` and `tests/test_bahasa_bening.py`.
- Keep every Python tool zero-dependency standard library only, with UTF-8 `sys.stdout` / `sys.stderr` reconfiguration for Windows.

## Local checks before opening a PR

```bash
python -m compileall -q skills benchmarks tests
python -m unittest discover -s tests -v
python benchmarks/run_benchmark.py
```

On Windows PowerShell:

```powershell
py -3 -m compileall -q skills benchmarks tests
py -3 -m unittest discover -s tests -v
py -3 benchmarks/run_benchmark.py
```

## License

By contributing, you agree your contributions are released under the repository's [MIT License](LICENSE).
