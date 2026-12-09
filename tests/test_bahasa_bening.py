import json
import os
import py_compile
import re
import subprocess
import sys
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "description",
    "version",
    "author",
    "homepage",
    "repository",
    "suggestedPrompts",
}

sys.path.insert(0, os.path.join(REPO_ROOT, "skills", "bn-slang"))
sys.path.insert(0, os.path.join(REPO_ROOT, "skills", "bn-compress"))
sys.path.insert(0, os.path.join(REPO_ROOT, "skills", "bn-diet"))
sys.path.insert(0, os.path.join(REPO_ROOT, "skills", "bn-guard"))

from normalize import normalize_text  # noqa: E402
from compress import optimize  # noqa: E402
from diet import compact_markdown  # noqa: E402
from guard import inspect_prompt  # noqa: E402


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def run_cli(rel_path, args=None, stdin_text=None):
    return subprocess.run(
        [sys.executable, os.path.join(REPO_ROOT, rel_path)] + (args or []),
        input=stdin_text,
        text=True,
        encoding="utf-8",
        capture_output=True,
    )


class RepoIntegrityTests(unittest.TestCase):
    def test_manifests_json_and_python_compile(self):
        manifest = read_json(os.path.join(REPO_ROOT, "plugin.json"))
        self.assertEqual(set(manifest.keys()) - ALLOWED_PLUGIN_KEYS, set())
        self.assertEqual(len(manifest.get("suggestedPrompts", [])), 3)

        for dirpath, _, files in os.walk(REPO_ROOT):
            if ".git" in dirpath or "__pycache__" in dirpath:
                continue
            for fn in files:
                p = os.path.join(dirpath, fn)
                if fn.endswith(".json"):
                    with self.subTest(json_file=os.path.relpath(p, REPO_ROOT)):
                        read_json(p)
                elif fn.endswith(".py"):
                    with self.subTest(py_file=os.path.relpath(p, REPO_ROOT)):
                        py_compile.compile(p, doraise=True)

    def test_dictionary_and_rule_volumes(self):
        slang = read_json(os.path.join(REPO_ROOT, "skills/bn-slang/slang_dict.json"))
        fillers = read_json(os.path.join(REPO_ROOT, "skills/bn-compress/fillers.json"))
        synonyms = read_json(os.path.join(REPO_ROOT, "skills/bn-compress/synonyms.json"))
        self.assertGreaterEqual(len(slang["entries"]), 150)
        self.assertGreaterEqual(len(fillers["fillers"]), 40)
        self.assertGreaterEqual(len(synonyms["synonyms"]), 45)

    def test_skills_frontmatter(self):
        skills_dir = os.path.join(REPO_ROOT, "skills")
        dirs = sorted(d for d in os.listdir(skills_dir) if os.path.isdir(os.path.join(skills_dir, d)))
        self.assertEqual(dirs, ["bn-compress", "bn-diet", "bn-guard", "bn-rules", "bn-slang", "bn-token"])
        for d in dirs:
            md_path = os.path.join(skills_dir, d, "SKILL.md")
            self.assertTrue(os.path.isfile(md_path), f"Missing SKILL.md in {d}")
            txt = read_text(md_path)
            m = re.match(r"^---\r?\n(.*?)\r?\n---", txt, re.DOTALL)
            self.assertIsNotNone(m, f"Missing frontmatter in {d}")
            fm = m.group(1)
            nm = re.search(r"^name:\s*(\S+)", fm, re.M)
            self.assertIsNotNone(nm)
            self.assertEqual(nm.group(1).strip("'" + '"'), d)
            self.assertRegex(fm, r"(?m)^description:\s*\S+")


class BahasaBeningFunctionalTests(unittest.TestCase):
    def test_entity_protection_and_slang_normalization(self):
        sample = 'Knp `fetch_yg()` di C:\\Users\\alkhaya\\gk.py sm https://example.com/yg-gk gk bs jalan bgt??? "yg gk" @yg_dev #yg_bug'
        res = normalize_text(sample)
        out = res["normalized"]
        self.assertIn("`fetch_yg()`", out)
        self.assertIn("C:\\Users\\alkhaya\\gk.py", out)
        self.assertIn("https://example.com/yg-gk", out)
        self.assertIn('"yg gk"', out)
        self.assertIn("@yg_dev", out)
        self.assertIn("#yg_bug", out)
        self.assertIn("Kenapa", out)
        self.assertIn("tidak bisa", out)
        self.assertIn("sangat", out)
        self.assertNotIn("???", out)

    def test_three_mode_compression_saves_tokens(self):
        verbose = (
            "Halo AI, mohon maaf sebelumnya jika mengganggu. Sebenarnya menurut saya pribadi "
            "tolong bantu saya untuk memberikan penjelasan mengenai kenapa kode `auth.py` ini "
            "gk bs jalan dengan menggunakan pendekatan yang rinci dan mendalam terima kasih banyak sebelumnya."
        )
        r_light = optimize(verbose, mode="light")
        r_bal = optimize(verbose, mode="balanced")
        r_agg = optimize(verbose, mode="aggressive")
        self.assertIn("`auth.py`", r_agg["optimized_text"])
        self.assertGreater(r_bal["tokens_saved"], 0)
        self.assertGreaterEqual(r_agg["tokens_saved"], r_bal["tokens_saved"])
        self.assertLessEqual(r_bal["optimized_tokens"], r_light["optimized_tokens"])

    def test_diet_preserves_hard_rules_and_code(self):
        md = (
            "# Aturan Proyek\n"
            "- NEVER commit API keys or secrets.\n"
            "- DILARANG menghapus database produksi tanpa izin pemilik.\n"
            "- Sebenarnya menurut saya pribadi tolong pastikan agar supaya bisa melakukan pengecekan terhadap log dengan menggunakan script.\n"
            "- Sebenarnya menurut saya pribadi tolong pastikan agar supaya bisa melakukan pengecekan terhadap log dengan menggunakan script.\n"
            "```bash\n"
            "python3 -m unittest discover\n"
            "```\n"
        )
        res = compact_markdown(md)
        txt = res["compacted_text"]
        self.assertIn("NEVER commit API keys or secrets.", txt)
        self.assertIn("DILARANG menghapus database produksi", txt)
        self.assertIn("python3 -m unittest discover", txt)
        self.assertEqual(len(res["duplicates_removed"]), 1)
        self.assertGreater(res["per_turn_saved"], 0)

    def test_guard_flags_ambiguity_and_risk(self):
        risky = inspect_prompt("hapus itu skrg")
        self.assertEqual(risky["verdict"], "HIGH_RISK")

        vague = inspect_prompt("benerin ini dong")
        self.assertEqual(vague["verdict"], "CLARIFY")

        safe = inspect_prompt("Jelaskan penyebab error 500 di `src/api.py` baris 42 tanpa mengubah file.")
        self.assertEqual(safe["verdict"], "SAFE")

    def test_all_cli_scripts_json_and_benchmark(self):
        r1 = run_cli("skills/bn-slang/normalize.py", ["--text", "knp gk bs jalan bgt??", "--json"])
        self.assertEqual(r1.returncode, 0)
        self.assertIn("tidak bisa", json.loads(r1.stdout)["normalized"].lower())

        r2 = run_cli("skills/bn-compress/compress.py", ["--text", "Halo AI tolong jelasin knp error", "--mode", "balanced", "--json"])
        self.assertEqual(r2.returncode, 0)
        self.assertIn("optimized_tokens", json.loads(r2.stdout))

        r3 = run_cli("skills/bn-token/tokencount.py", ["--a", "Tolong bantu saya melakukan pengecekan", "--b", "Cek ini", "--json"])
        self.assertEqual(r3.returncode, 0)
        self.assertGreater(json.loads(r3.stdout)["tokens_saved"], 0)

        r4 = run_cli("skills/bn-diet/diet.py", ["--json"], stdin_text="# Rules\n- WAJIB tes dulu.\n- Silakan melakukan pengecekan terhadap log dengan menggunakan tool.\n")
        self.assertEqual(r4.returncode, 0)
        self.assertIn("WAJIB tes dulu.", json.loads(r4.stdout)["compacted_text"])

        r5 = run_cli("skills/bn-guard/guard.py", ["--text", "hapus itu skrg", "--json"])
        self.assertEqual(r5.returncode, 1)
        self.assertEqual(json.loads(r5.stdout)["verdict"], "HIGH_RISK")

        r6 = run_cli("benchmarks/run_benchmark.py", ["--json"])
        self.assertEqual(r6.returncode, 0)
        bench = json.loads(r6.stdout)
        self.assertEqual(bench["samples"], 12)
        by_mode = {m["mode"]: m for m in bench["modes"]}
        self.assertGreater(by_mode["balanced"]["tokens_saved"], 0)
        self.assertGreaterEqual(by_mode["aggressive"]["tokens_saved"], by_mode["balanced"]["tokens_saved"])


if __name__ == "__main__":
    unittest.main()
