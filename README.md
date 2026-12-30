# free-agent

Made by [Pixel Agent Office](https://pixel-agent-office.pages.dev): pixel art offices and live dashboards for AI agents and bots.

A ready-made setup that runs [OpenCode](https://github.com/anomalyco/opencode), the open-source AI coding agent, on free AI tiers and local models only. Paid providers are switched off, every shell command asks you first, secret files are blocked, and the agent keeps a small notes file it reads at the start of each task.

> **Support this project:** if it saves you time, [buy me a coffee on Ko-fi](https://ko-fi.com/wholescode). Need a custom bot, data logger or dashboard? See [our website](https://pixel-agent-office.pages.dev) or [hire me on Fiverr](https://www.fiverr.com/wholescode/build-a-live-pixel-art-office-dashboard-for-your-ai-agents-or-bots).

> **Not affiliated with OpenCode.** This repo is a config and launcher for OpenCode. It is not built by the OpenCode team and is not affiliated with them in any way. OpenCode is not included: you install it from its own source. OpenCode is MIT-licensed, © opencode.

## What's in it

| File | What it does |
|---|---|
| `opencode.json` | OpenCode config: free providers only, permission rules, the `/learn` command, the optional local `qwen` helper |
| `AGENTS.md` | Standing instructions the agent reads every session |
| `memory/LESSONS.md` | The agent's notes: read at the start of each task, one dated line added at the end |
| `free_agent.py` | Launcher: loads `.env`, clears the variables in `clear-env.txt`, checks your setup, starts OpenCode. Also blocks and unblocks folders |
| `Start-FreeAgent.cmd`, `start-free-agent.sh` | Double-click (Windows) or `bash` (Linux) wrappers for the launcher |
| `clear-env.txt` | Variables removed before the agent starts (paid AI keys and account tokens by default) |
| `.env.example` | Where your free keys go (copy it to `.env`) |
| `ollama/Modelfile` | Optional local helper model for Ollama |
| `example/` | A first task to try |
| `tests/` | Tests for the launcher and config (standard library only) |

## What you need

- **OpenCode 2.x** (tested with 2.7.0). This config uses the 2.x format.
- **Python 3.8+** for the launcher (standard library only).
- **At least one** of: a free [Groq](https://console.groq.com/keys) key, a free [OpenRouter](https://openrouter.ai/settings/keys) key, a [Gemini API](https://aistudio.google.com/apikey) key on the free tier, or [Ollama](https://ollama.com/download) for local models.

## Setup on Windows

1. Install [Node.js](https://nodejs.org) (LTS) and [Python 3](https://www.python.org/downloads/) (tick "Add python.exe to PATH").
2. Install OpenCode from its own source, in PowerShell:
   ```
   npm i -g @opencode/cli@latest
   ```
   Other install methods are in the [OpenCode README](https://github.com/anomalyco/opencode#installation).
3. Download this repo (**Code > Download ZIP**) and unzip it, for example to `Documents\FreeAgent`.
4. Copy `.env.example` to `.env` and paste the keys you have. One is enough.
5. Double-click `Start-FreeAgent.cmd`. It checks your setup first and says exactly what is missing.

## Setup on Ubuntu

```bash
sudo apt install -y git python3 nodejs npm      # or Node.js LTS from nodejs.org
sudo npm i -g @opencode/cli@latest              # or another method from the OpenCode README
git clone https://github.com/ttvwholes-bot/free-agent.git ~/FreeAgent
cd ~/FreeAgent
cp .env.example .env && nano .env               # paste at least one key
bash start-free-agent.sh check                  # check only
bash start-free-agent.sh                        # check, then start
```

## The free providers

Checked on December 30, 2026. Free tiers and model names change often: check each provider's own pages.

| Provider | Key in `.env` | Notes |
|---|---|---|
| Groq | `GROQ_API_KEY` | Default model `groq/openai/gpt-oss-120b`. The free plan has small per-minute token limits (about 8,000 tokens a minute for this model when we checked), so long tasks pause between steps. [Limits](https://console.groq.com/docs/rate-limits) |
| OpenRouter, free models only | `OPENROUTER_API_KEY` | The config adds a provider called `orfree` that lists only `:free` model ids. OpenRouter allows 20 requests a minute and 50 a day on free models (1,000 a day once you have bought at least 10 credits). Some free models' providers may keep prompts or train on them: check each model's page. [Limits](https://openrouter.ai/docs/api/reference/limits) |
| Gemini | `GEMINI_API_KEY` | Use a key from a Google Cloud project with billing turned off, so only the free tier is used and nothing is charged. On the free tier Google may use your prompts and answers to improve its products and human reviewers may read them, so don't send sensitive, confidential or personal information. You must be 18 or older. [Terms](https://ai.google.dev/gemini-api/terms) |
| Ollama (local) | none | Free, private, no rate limits, runs on your own computer. Optional helper: `ollama pull qwen3.5:2b`, then `ollama create qwen3.5-agent:2b -f ollama/Modelfile`. |

Use one account and your own key per provider. This setup does not rotate keys or accounts and does nothing to get around rate limits. When a limit is reached, wait or pick another model with `/models`.

Web search uses OpenCode's built-in Exa search (it works without a key). Searches go to Exa, and every page fetch asks you first.

## Safety: what it does, and what it can't do

- **Free providers only.** A policy in `opencode.json` denies every provider except `groq`, `orfree`, `google` and `ollama`, even if you signed in to a paid one before.
- **Keys you don't want the agent to have are removed.** The launcher clears the variables in `clear-env.txt` (paid AI keys, AWS, GitHub tokens) for its own window only, and won't start if one is still set. It starts `opencode --standalone`, a private server that gets this cleaned environment, not a background server started earlier with your full one.
- **Every shell command asks first.** Edits inside the folder are allowed; anything outside the folder asks. Web fetches ask, and fetches to your own computer or local network are denied.
- **Blocked by default:** `.env` files, `.pem` files, and any path containing `.ssh`, `.gnupg` or `.aws`.
- **Honest limit:** blocks are pattern rules. OpenCode's file tools (read, edit, list, search) obey them. Shell commands are only matched as text, so a command can reach a blocked folder through a wildcard, a variable or a relative path. In our own test a wildcard command got past the block. **Your approval of each command is the real protection.** Read every command before you approve it, and don't start OpenCode with `--auto` (the launcher refuses it).
- It is an AI agent and it can be wrong. Keep backups or use git in the folders it works on.

## Folders to block

Block any folder or file name you never want the agent to touch (for example a folder with banking or tax files):

```
python free_agent.py block my-private-folder      # Linux: python3
python free_agent.py unblock my-private-folder
python free_agent.py blocked                      # list what is blocked
```

A block matches every path that contains that text. Matching can be case-sensitive, so add each spelling you use. Restart Free Agent after a change.

## Memory and /learn

- `AGENTS.md` holds the standing instructions. `memory/LESSONS.md` is loaded at the start of every task.
- When a task ends, the agent adds one dated line to `memory/LESSONS.md`. Type `/learn` to make it save a line now.
- These are plain notes on your computer. The models do not learn or retrain from them. Never put keys or passwords in them. If you put your folder in git, your notes go with it.

## Launcher commands

```
python free_agent.py              check, then start OpenCode here
python free_agent.py check        check only
python free_agent.py blocked      list blocked names
python free_agent.py block NAME   block every path that contains NAME
python free_agent.py unblock NAME remove that block
```

If no key is set and Ollama isn't running, it stops with a message that says where to get a free key and where to put it. If the default model's provider has no key, it starts and tells you to pick another model with `/models`.

## Tests

```
python -m unittest discover -s tests -v           # Linux: python3
```

## Credits and licence

- [OpenCode](https://github.com/anomalyco/opencode) (MIT) does the real work. This repo only configures and launches it.
- Models are pulled or used by you under each provider's own terms and licences.
- This repo: MIT licence, see `LICENSE`.
