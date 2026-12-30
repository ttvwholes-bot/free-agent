#!/usr/bin/env python3
"""Free Agent launcher: checks the setup, cleans the environment, then starts OpenCode on free models.

  python free_agent.py               check, then start OpenCode in this folder
  python free_agent.py check         check only, start nothing
  python free_agent.py blocked       list the blocked names
  python free_agent.py block NAME    block every path that contains NAME
  python free_agent.py unblock NAME  remove that block

Standard library only (Python 3.8+). It never prints a key's value.
"""
import json
import os
import shutil
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "opencode.json")
ENV_FILE = os.path.join(HERE, ".env")
CLEAR_FILE = os.path.join(HERE, "clear-env.txt")
BLOCK_ACTIONS = ("read", "edit", "glob", "grep", "external_directory", "shell")
HELPER_MODEL = "qwen3.5-agent:2b"
OLLAMA_TAGS = "http://127.0.0.1:11434/api/tags"
INSTALL_OPENCODE = ("OpenCode is not installed. Install it from its own source, for example:\n"
                    "  npm i -g @opencode/cli@latest\n"
                    "Other ways: https://github.com/anomalyco/opencode#installation")
# provider id in opencode.json, name, key variables (any one is enough), where to get a free key
PROVIDERS = [
    ("groq", "Groq", ("GROQ_API_KEY",), "https://console.groq.com/keys"),
    ("orfree", "OpenRouter (free models)", ("OPENROUTER_API_KEY",), "https://openrouter.ai/settings/keys"),
    ("google", "Gemini", ("GEMINI_API_KEY", "GOOGLE_GENERATIVE_AI_API_KEY"), "https://aistudio.google.com/apikey"),
]


class SetupError(Exception):
    """A problem the user has to fix; the message says how."""


# ---------- environment ----------

def load_env_file(path, env):
    """Copies KEY=VALUE lines from a .env file into env (a dict). Returns the names set; values stay unprinted."""
    if not os.path.isfile(path):
        return []
    names = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key.startswith("export "):
                key = key[len("export "):].strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            if key.replace("_", "").isalnum() and value:
                env[key] = value
                names.append(key)
    return names


def read_clear_list(path):
    """Names from clear-env.txt; a name ending in * is a prefix."""
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8-sig") as f:
        return [s.strip() for s in f if s.strip() and not s.strip().startswith("#")]


def _matches(name, pattern):
    name, pattern = name.upper(), pattern.upper()
    return name.startswith(pattern[:-1]) if pattern.endswith("*") else name == pattern


def clear_env(env, patterns):
    """Removes every variable that matches a pattern. Returns the removed names."""
    gone = [k for k in list(env) if any(_matches(k, p) for p in patterns)]
    for k in gone:
        del env[k]
    return gone


def has_key(env, names):
    return any(env.get(n, "").strip() for n in names)


# ---------- config ----------

def load_config(path=CONFIG):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        raise SetupError(f"{os.path.basename(path)} is missing. Download the repo again or restore it from git.")
    except ValueError as e:
        raise SetupError(f"{os.path.basename(path)} is not valid JSON: {e}. Fix that line or restore the file from git.")


def save_config(cfg, path=CONFIG):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(cfg, indent=2) + "\n")
    os.replace(tmp, path)


def blocked_names(cfg):
    """Names with a deny rule for every block action."""
    seen = {}
    for r in cfg.get("permissions", []):
        res = r.get("resource", "")
        if r.get("effect") == "deny" and r.get("action") in BLOCK_ACTIONS and len(res) > 2 and res[0] == res[-1] == "*":
            seen.setdefault(res[1:-1], set()).add(r["action"])
    return sorted(n for n, acts in seen.items() if acts == set(BLOCK_ACTIONS))


def _check_name(name):
    name = (name or "").strip()
    if not name or any(c in name for c in '*?"[]{}'):
        raise SetupError("Give a folder or file name without * ? \" [ ] { }, for example: block my-private-folder")
    return name


def block(cfg, name):
    name = _check_name(name)
    rules = cfg.setdefault("permissions", [])
    have = {(r.get("action"), r.get("resource"), r.get("effect")) for r in rules}
    added = 0
    for action in BLOCK_ACTIONS:
        rule = (action, f"*{name}*", "deny")
        if rule not in have:
            rules.append({"action": action, "resource": f"*{name}*", "effect": "deny"})
            added += 1
    return added


def unblock(cfg, name):
    name = _check_name(name)
    rules = cfg.get("permissions", [])
    keep = [r for r in rules if not (r.get("effect") == "deny" and r.get("resource") == f"*{name}*"
                                     and r.get("action") in BLOCK_ACTIONS)]
    cfg["permissions"] = keep
    return len(rules) - len(keep)


# ---------- checks ----------

def ollama_status(url=OLLAMA_TAGS, which=shutil.which):
    """(installed, running, model names). Only asks this computer (127.0.0.1)."""
    installed = which("ollama") is not None
    try:
        with urllib.request.urlopen(url, timeout=1.5) as r:
            models = [m.get("name", "") for m in json.load(r).get("models", [])]
        return installed, True, models
    except Exception:
        return installed, False, []


def check(env, cfg, ollama=ollama_status, which=shutil.which, out=print):
    """Prints a short report. Returns 0 when at least one free AI is ready, 2 when none is, 3 without OpenCode."""
    model = cfg.get("model", "")
    out(f"Config: opencode.json OK, default model {model or '(none set)'}")
    ready = []
    for pid, label, names, url in PROVIDERS:
        if has_key(env, names):
            out(f"{label}: key found")
            ready.append(pid)
        else:
            out(f"{label}: no key. Get a free one at {url} and put {names[0]}=... in .env")
    installed, running, models = ollama()
    if running:
        ready.append("ollama")
        helper = any(m.split(":latest")[0] == HELPER_MODEL for m in models)
        out("Ollama: running" + ("" if helper else
            f". Optional helper missing: ollama pull qwen3.5:2b, then ollama create {HELPER_MODEL} -f ollama/Modelfile"))
    elif installed:
        out("Ollama: installed but not running. Start the Ollama app (or: ollama serve) to use local models.")
    else:
        out("Ollama: not installed (optional, for free local models: https://ollama.com/download)")
    code = 0
    if which("opencode") is None:
        out(INSTALL_OPENCODE)
        code = 3
    if not ready:
        out("No free AI is set up yet. Copy .env.example to .env and paste at least one key, or install Ollama. Not starting.")
        return 2
    default = model.split("/", 1)[0]
    if default and default not in ready:
        out(f"Note: the default model {model} has no key here. Inside OpenCode type /models and pick a model from "
            f"a provider marked ready above, or change \"model\" in opencode.json.")
    return code


# ---------- start ----------

def opencode_command(which=shutil.which, os_name=os.name):
    path = which("opencode")
    if path is None:
        raise SetupError(INSTALL_OPENCODE)
    cmd = [path, "--standalone"]   # a private server started from this cleaned environment
    if os_name == "nt" and path.lower().endswith((".cmd", ".bat")):
        cmd = [os.environ.get("COMSPEC", "cmd.exe"), "/c"] + cmd
    return cmd


def prepare_env(base_env, env_file=ENV_FILE, clear_file=CLEAR_FILE):
    """A copy of the environment with .env loaded and the clear-env.txt names removed."""
    env = dict(base_env)
    load_env_file(env_file, env)
    patterns = read_clear_list(clear_file)
    clear_env(env, patterns)
    left = [k for k in env if any(_matches(k, p) for p in patterns)]
    if left:
        raise SetupError(f"Could not clear {', '.join(sorted(left))}. Not starting.")
    return env


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if any(a in ("--auto", "--yolo") for a in args):
        print("Free Agent never runs with --auto: every shell command must ask you first.")
        return 1
    try:
        if args[:1] == ["blocked"]:
            names = blocked_names(load_config())
            print("Blocked: " + (", ".join(names) if names else "nothing"))
            return 0
        if args[:1] in (["block"], ["unblock"]):
            if len(args) != 2:
                raise SetupError(f"Usage: {args[0]} NAME")
            cfg = load_config()
            n = (block if args[0] == "block" else unblock)(cfg, args[1])
            save_config(cfg)
            done = "blocked" if args[0] == "block" else "unblocked"
            print(f"{args[1]} {done} ({n} rules changed). Restart Free Agent to use it.")
            return 0
        if args and args[0] != "check":
            raise SetupError("Commands: check, blocked, block NAME, unblock NAME (or nothing, to start).")
        cfg = load_config()
        env = prepare_env(os.environ)
        code = check(env, cfg)
        if args[:1] == ["check"] or code:
            return code
        print("Starting OpenCode. Every shell command will ask you first: read it before you approve.")
        try:
            return subprocess.call(opencode_command(), cwd=HERE, env=env)
        except KeyboardInterrupt:
            return 130
    except SetupError as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
