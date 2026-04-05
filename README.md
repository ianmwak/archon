# Archon

A self-hosted personal AI assistant built on a 3-layer architecture that separates intent, decision-making, and execution.

## Why

LLMs are probabilistic. Most automation logic needs to be deterministic. If you let the AI handle everything end-to-end, errors compound — 90% accuracy per step becomes 59% success over 5 steps. Archon fixes that by keeping the AI in the orchestration layer and pushing all execution into testable Python scripts.

## Architecture

```
directives/     → Markdown SOPs — what to do, what tools to use, expected outputs
execution/      → Deterministic Python scripts — API calls, data processing, file ops
orchestration   → The AI — reads directives, routes to scripts, handles errors
```

**Layer 1 — Directives** define goals and workflows in plain language, like instructions you'd give a capable employee. They're living documents that get updated as the system learns.

**Layer 2 — Orchestration** is the AI's job: read the directive, decide which scripts to call and in what order, handle errors, ask for clarification when needed.

**Layer 3 — Execution** is purely deterministic Python. No guessing, no hallucinating — just reliable, repeatable scripts that do exactly one thing well.

## Integrations

- **Gmail** — read, draft, and send emails across personal and work accounts
- **Google Calendar** — read events, schedule new ones
- **Google Drive** — list, download, and organize files
- **Finance** — local SQLite database for expense tracking and receipt processing
- **MyTime** — work schedule scraping (Target WFM)
- **Open WebUI** — tool exports for use with local AI models via Ollama

## Setup

```bash
git clone https://github.com/ianmwak/archon.git
cd archon
pip install -r requirements.txt
cp .env.example .env  # add your API keys
```

> Google OAuth credentials (`credentials.json`, `token*.json`) and all secrets are excluded from this repo. See directives for setup instructions.

## Structure

```
archon/
├── directives/         # Markdown SOPs
├── execution/          # Python scripts
├── config/             # Account and integration config (gitignored)
├── data/               # Local databases and exports
├── run_bot.bat         # Launch the assistant
└── start_ui.bat        # Launch the web UI
```

## Built with AI-assisted development
