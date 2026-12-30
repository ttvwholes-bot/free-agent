import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import free_agent as fa  # noqa: E402

NO_OLLAMA = lambda: (False, False, [])        # noqa: E731
HAS_OPENCODE = lambda name: "/usr/bin/" + name  # noqa: E731
NO_OPENCODE = lambda name: None                # noqa: E731


def run_check(env, cfg=None, ollama=NO_OLLAMA, which=HAS_OPENCODE):
    lines = []
    code = fa.check(env, cfg or fa.load_config(), ollama=ollama, which=which, out=lines.append)
    return code, "\n".join(lines)


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.cfg = fa.load_config()

    def test_free_providers_only(self):
        pol = self.cfg["policies"]
        self.assertEqual(pol[0], {"action": "provider.use", "resource": "*", "effect": "deny"})
        allowed = {p["resource"] for p in pol if p["effect"] == "allow"}
        self.assertEqual(allowed, {"groq", "orfree", "google", "ollama"})
        self.assertIn(self.cfg["model"].split("/")[0], allowed)

    def test_openrouter_lists_free_models_only(self):
        models = self.cfg["providers"]["orfree"]["models"]
        self.assertTrue(models)
        self.assertTrue(all(m.endswith(":free") for m in models))

    def test_shell_and_outside_folder_ask(self):
        rules = {(r["action"], r["resource"]): r["effect"] for r in self.cfg["permissions"]}
        self.assertEqual(rules[("shell", "*")], "ask")
        self.assertEqual(rules[("external_directory", "*")], "ask")
        self.assertEqual(rules[("webfetch", "*")], "ask")
        self.assertFalse(any(r["action"] == "shell" and r["effect"] == "allow" for r in self.cfg["permissions"]))

    def test_secrets_blocked_by_default(self):
        self.assertEqual(fa.blocked_names(self.cfg), [".aws", ".gnupg", ".ssh"])
        reads = {r["resource"] for r in self.cfg["permissions"] if r["action"] == "read" and r["effect"] == "deny"}
        self.assertTrue({"*.env", "*.env.*", "*.pem"} <= reads)

    def test_learn_command_and_memory(self):
        self.assertIn("learn", self.cfg["commands"])
        self.assertNotIn("model", self.cfg["commands"]["learn"])   # uses whatever model is active
        self.assertEqual(self.cfg["instructions"], ["memory/LESSONS.md"])
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "memory", "LESSONS.md")))

    def test_sharing_off(self):
        self.assertEqual(self.cfg["share"], "disabled")


class EnvTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_env_file(self):
        path = self.write(".env", '# comment\nGROQ_API_KEY="abc"\nexport GEMINI_API_KEY=\'xyz\'\nOPENROUTER_API_KEY=\nbad line\n')
        env = {}
        self.assertEqual(fa.load_env_file(path, env), ["GROQ_API_KEY", "GEMINI_API_KEY"])
        self.assertEqual(env, {"GROQ_API_KEY": "abc", "GEMINI_API_KEY": "xyz"})

    def test_missing_env_file(self):
        self.assertEqual(fa.load_env_file(os.path.join(self.dir, "none"), {}), [])

    def test_clear_prefix_and_exact(self):
        env = {"OPENAI_API_KEY": "1", "openai_base_url": "2", "GH_TOKEN": "3", "GH_TOKENS_X": "4", "GROQ_API_KEY": "5"}
        gone = fa.clear_env(env, ["OPENAI_*", "GH_TOKEN"])
        self.assertEqual(sorted(gone), ["GH_TOKEN", "OPENAI_API_KEY", "openai_base_url"])
        self.assertEqual(env, {"GH_TOKENS_X": "4", "GROQ_API_KEY": "5"})

    def test_prepare_env_clears_after_loading(self):
        env_file = self.write(".env", "ANTHROPIC_API_KEY=paid\nGROQ_API_KEY=free\n")
        clear = self.write("clear-env.txt", "# paid\nANTHROPIC_*\n")
        env = fa.prepare_env({"ANTHROPIC_BASE_URL": "x", "PATH": "/bin"}, env_file, clear)
        self.assertEqual(env, {"PATH": "/bin", "GROQ_API_KEY": "free"})

    def test_shipped_clear_list(self):
        pats = fa.read_clear_list(os.path.join(ROOT, "clear-env.txt"))
        self.assertIn("ANTHROPIC_*", pats)
        for key in ("GROQ_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY"):
            self.assertFalse(any(fa._matches(key, p) for p in pats), key)


class CheckTests(unittest.TestCase):
    def test_no_keys_gives_clear_message(self):
        code, text = run_check({})
        self.assertEqual(code, 2)
        self.assertIn("Copy .env.example to .env", text)
        self.assertIn("https://console.groq.com/keys", text)
        self.assertIn("Not starting", text)

    def test_one_key_is_enough(self):
        code, text = run_check({"GROQ_API_KEY": "k"})
        self.assertEqual(code, 0)
        self.assertIn("Groq: key found", text)
        self.assertNotIn("Note:", text)

    def test_key_value_never_printed(self):
        _, text = run_check({"GROQ_API_KEY": "secret-value-123"})
        self.assertNotIn("secret-value-123", text)

    def test_default_model_without_key_says_what_to_do(self):
        code, text = run_check({"GEMINI_API_KEY": "k"})
        self.assertEqual(code, 0)
        self.assertIn("/models", text)

    def test_ollama_alone_is_enough(self):
        code, text = run_check({}, ollama=lambda: (True, True, ["qwen3.5-agent:2b"]))
        self.assertEqual(code, 0)
        self.assertIn("Ollama: running", text)
        code, text = run_check({}, ollama=lambda: (True, True, []))
        self.assertIn("ollama create qwen3.5-agent:2b", text)

    def test_missing_opencode(self):
        code, text = run_check({"GROQ_API_KEY": "k"}, which=NO_OPENCODE)
        self.assertEqual(code, 3)
        self.assertIn("npm i -g @opencode/cli@latest", text)
        with self.assertRaises(fa.SetupError):
            fa.opencode_command(which=NO_OPENCODE)

    def test_windows_cmd_shim_runs_through_cmd(self):
        cmd = fa.opencode_command(which=lambda n: r"C:\npm\opencode.CMD", os_name="nt")
        self.assertEqual(cmd[1:], ["/c", r"C:\npm\opencode.CMD", "--standalone"])
        self.assertEqual(fa.opencode_command(which=lambda n: "/usr/bin/opencode", os_name="posix"),
                         ["/usr/bin/opencode", "--standalone"])


class BlockTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(json.dumps(fa.load_config()))

    def test_block_and_unblock(self):
        self.assertEqual(fa.block(self.cfg, "my-private-folder"), 6)
        self.assertEqual(fa.block(self.cfg, "my-private-folder"), 0)
        self.assertIn("my-private-folder", fa.blocked_names(self.cfg))
        self.assertEqual(fa.unblock(self.cfg, "my-private-folder"), 6)
        self.assertNotIn("my-private-folder", fa.blocked_names(self.cfg))

    def test_bad_names_refused(self):
        for bad in ("", "  ", "a*b", 'x"y'):
            with self.assertRaises(fa.SetupError):
                fa.block(self.cfg, bad)

    def test_bad_json_message(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        path = os.path.join(d, "opencode.json")
        with open(path, "w") as f:
            f.write("{ not json")
        with self.assertRaises(fa.SetupError) as e:
            fa.load_config(path)
        self.assertIn("not valid JSON", str(e.exception))


class MainTests(unittest.TestCase):
    def test_auto_refused(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(fa.main(["--auto"]), 1)
        self.assertIn("never runs with --auto", buf.getvalue())

    def test_unknown_command(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(fa.main(["frobnicate"]), 1)
        self.assertIn("Commands:", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
