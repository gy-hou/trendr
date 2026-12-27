<p align="center">
  <h1 align="center">TrendR</h1>
  <p align="center"><strong>Trend Research — Automated Literature Review + Platform Trend Monitoring + Obsidian Knowledge Management</strong></p>
  <p align="center">4 Agents · 8 Skills · 9-Source Search · 9-Platform Trends · Basic / Full Install</p>
  <p align="center">
    <a href="#trendr-radar">Radar demo</a> · <a href="#installation">Install</a> · <a href="#usage">Usage</a> · <a href="#architecture">Architecture</a>
  </p>
  <p align="center">
    <a href="./README.md">中文</a> | English
  </p>
</p>

---

## TrendR Radar

**Which papers should you read first this week?** Radar turns successive Paper Scout runs into an offline reading page. It compares identifiers and titles across runs, then shortlists up to three previously unseen entries using your topic filters and the original scores.

These local screenshots use a [fictional example about shade and walking](./examples/radar/). The source labels are simulated. Of **16 entries** in the second run, 8 appeared before, 1 needs an ID check because its title matches an earlier entry, and 7 appear for the first time in these runs. An older paper can still be new to the list.

![Radar overview showing the three suggested reads and a breakdown of the sample pool](./assets/radar/overview.png)

| Track a topic | Check the evidence |
| --- | --- |
| [![Topic filters and matching records by year and score](./assets/radar/topics.png)](./assets/radar/topics.png) | [![Sample snippet, source row, reading decision and note](./assets/radar/evidence.png)](./assets/radar/evidence.png) |
| Remove 室内 (indoor) from the exclusions. The match count rises from 8 to 9. | Open the first entry. Were the routes equally long? Mark it for verification and note what to check in the full text. |

### Try the offline demo

Run this from the repository root with Python 3.10 or later. The demo needs no API key or model calls.

```sh
python3 cli.py radar examples/radar/current \
  --history examples/radar/previous --profile examples/radar/profile.json \
  -o .trendr/demo.html --open
```

The browser stores your reading decisions and notes locally. Generated HTML embeds the search records, topics, hints and any optional materials you supply. **Rebuild from the sample inputs for sharing.** Keep personal pages, snapshots and backups private.

[Reader and input formats](./docs/radar.md) · [Optional blind evaluation](./docs/radar_trial.md) (both in Chinese)

### Research feed preview

Follow researchers, universities, or companies to see their papers and updates. In the People view, you can go from a paper summary to the author's comments on X.

![Research feed prototype showing papers and X posts alongside a list of researchers and their affiliations](./assets/radar/research-feed.png)

*The people, affiliations, papers, and posts shown here are fictional. The offline demo above does not include this prototype.*

## Literature review

Tell your Agent one sentence. TrendR handles the rest.

```
You: "Survey the latest advances in agentic RAG 2025"

TrendR:
  → 9-source parallel search, 81 candidate papers found
  → Deep-read 11 papers, structured notes + comparison matrix
  → 14KB literature review (taxonomy, gap analysis, BibTeX)
  → Auto-archived to Obsidian, paper pool persisted
  → Notifies you: Done ✅
```

Inspired by [karpathy/autoresearch](https://github.com/karpathy/autoresearch) — redesigned from "LLM training optimization" to "paper search + literature review."

> TrendR is a research-agent harness system, evolving toward a domain-specific agent OS.

---

## What Problem It Solves

| Step | Manual | TrendR |
|------|--------|--------|
| Cross-platform paper search | 3–4 hrs | 5 min (9 sources parallel) |
| Filter relevant papers | 2–3 hrs | Auto score 1–5 + dedup |
| Deep read + notes | 8–12 hrs | Structured extraction (problem / method / result / limitation) |
| Write literature review | 6–8 hrs | Auto-generated (taxonomy + gap analysis + trends) |
| BibTeX references | 1–2 hrs | Automatic |
| Archive to knowledge base | 1 hr | Auto-sync to Obsidian |
| **Total** | **~20–30 hrs** | **~30 min wait** |

---

## What's Inside

**Core (Basic + Full)**

| Type | Name | Role |
|------|------|------|
| Agent | `paper-scout` | 9-source search + score + dedup |
| Agent | `paper-analyzer` | Deep read + structured notes + comparison matrix |
| Agent | `review-lead` | Pipeline orchestration + survey writing |
| Agent | `verifier` | Citation validity / claim accuracy / taxonomy consistency |
| Skill | `paper-scout` | 9 academic API playbooks (10KB) |
| Skill | `paper-analyzer` | Structured extraction templates |
| Skill | `review-writer` | Survey template + quality checklist |
| Skill | `verifier` | VERIFY rules + verify.json output protocol |
| Skill | `research-vault` | Obsidian persistence + paper pool index |
| Skill | `trendr-watchdog` | Runtime supervision + timeout auto-resume + checkpoint recovery |
| Skill | `platform-hotspots` | 9-platform trend scraping (Zhihu / XHS / X / Reddit / YouTube / GitHub / HN / PH) |
| Skill | `chrome-cdp-setup` | Chrome 146+ CDP dual-instance + cookie sync + troubleshooting |
| Runtime | `engine/` | v2 engine: state machine + validators + watchdog + adapters |
| Runtime | `cli.py` | `run`, `resume`, `status`, `hotspots`, `hotspots-template`, `radar`, `radar-trial` |

**Full Mode Extras**

| Component | Function | Without it |
|-----------|----------|-----------|
| Scrapling | Deep-crawl JS-rendered pages | Static APIs only, slightly lower coverage |
| Zotero | Library sync, auto-import DOI | BibTeX still generated locally |
| Obsidian + obsidian-cli | Paper cards + review archive + daily logs | Results saved to `~/research/` only |
| Nano-pdf | Full-text PDF reading | Abstract/metadata only |
| Context7 | Precise library docs for codex-coder | Falls back to web search |

**Fallback Layer (not enabled by default)**

| Component | Trigger |
|-----------|---------|
| Playwright | JS rendering gaps, login-gated pages, or explicit user request only |

---

## Choose Your Runtime

| Use case | Runtime | Why |
|----------|---------|-----|
| Interactive research, ad-hoc queries | **Claude Code** ← recommended | Slash commands, subagents, SessionStart resume |
| Embedded in a code project | **Codex** | `skills/*/codex.md` + `agents/*/codex.md` integrate directly with code context |
| Daily scheduled automation, unattended | **OpenClaw** | Stable cron + supervisor for long-running jobs |

> All three share the same knowledge files (`skills/*/SKILL.md`) and state machine (`engine/`); only the runtime-specific sibling files differ. The Runtime Router in each SKILL.md automatically puts non-active runtime blocks to sleep: OpenClaw reads `SKILL.md`, Claude Code reads `claude-code.md`, and Codex reads `codex.md`.

## Runtime Authority Files

TrendR's multi-runtime workflow is built around shared knowledge plus runtime-specific authority files, not one universal prompt:

| Layer | OpenClaw | Claude Code | Codex |
|-------|----------|-------------|-------|
| Shared skill knowledge | `skills/*/SKILL.md` | `skills/*/SKILL.md` | `skills/*/SKILL.md` |
| Runtime-specific skill instructions | in `SKILL.md` | `skills/*/claude-code.md` | `skills/*/codex.md` |
| Shared agent contract | `agents/*/CONTRACT.md` | `agents/*/CONTRACT.md` | `agents/*/CONTRACT.md` |
| Runtime-specific agent instructions | `agents/*/SOUL.md` | `agents/*/claude-code.md` | `agents/*/codex.md` |

Auto-detection order:
- explicit `--platform` / `TRENDR_PLATFORM` always wins
- otherwise: `OPENCLAW_SESSION_ID > CODEX_* > CLAUDE_CODE_* > cli`
- non-target runtime blocks must be treated as `dormant`

## Compatible Runtimes

| Platform | Support | Best for |
|----------|---------|----------|
| **Claude Code** | **Primary (v2.1.0+)** | Interactive research; `/tr research`, `/tr hotspots`, resume |
| **Codex** | Full | Code-project-embedded research; install via `./install.sh --codex` |
| **OpenClaw** | Full (legacy) | Daily cron automation; unattended overnight runs; browser CDP |
| **Standalone CLI** | v2 engine | Scripted pipeline; `python cli.py run --topic "..." --platform cli` |
| **Other agents** | Skills readable | `SKILL.md` is standard Markdown; API URLs are directly copyable |

> For Claude Code unattended / daily scheduling, see [`plan/future.md`](./plan/future.md).

Unified runtime contract:
- canonical runtime: `claude-code` (primary), `openclaw`, `codex`, `cli`
- alias: `claudecode -> claude-code`
- detection priority: CLI `--platform` > `TRENDR_PLATFORM` > `OPENCLAW_SESSION_ID` > `CODEX_*` > `CLAUDE_CODE_*` > `cli`
- each skill executes only the matching runtime block; non-target blocks are marked `dormant` and skipped

---

## Prerequisites

**Basic mode (minimum)**
- macOS or Linux
- Node.js 18+
- [OpenClaw](https://openclaw.ai) installed with `openclaw onboard` (or use Claude Code / Codex to read Skills directly)
- Any LLM supported by OpenClaw (MiniMax M2.5 / Claude / GPT / etc.)

**CLI mode (standalone)**
- Python 3
- Runtime-native credentials (either path):
  - `--platform codex`: Codex App session or `codex` CLI login
  - `--platform claude-code`: Claude Code session or `claude` CLI login
- Or API-key fallback: `OPENAI_API_KEY` (preferred) or `ANTHROPIC_API_KEY`
- Optional: `TRENDR_PROVIDER=auto|openai|anthropic` (default `auto`)
- Optional: `TRENDR_MODEL` to override default model (OpenAI default `gpt-5.4-mini`, Anthropic default `claude-sonnet-4-20250514`)
- Optional: `TRENDR_PLATFORM` to explicitly set runtime (overrides auto-detection)

**Full mode (additional)**
- [Obsidian](https://obsidian.md) App + obsidian-cli (`brew install obsidian-cli`)
- Python 3 + `pip install scrapling`
- Zotero App + [API Key](https://www.zotero.org/settings/keys)
- (Optional) Playwright: `npm install -g @playwright/mcp`

---

## Installation

**Claude Code (recommended)**
```bash
git clone https://github.com/gy-hou/trendr.git
cd trendr
./install.sh --claude-code        # installs agent stubs + slash commands
```
Then in Claude Code: `/tr research "your topic"`

**Codex**
```bash
./install.sh --codex
python3 cli.py run --topic "your topic" --platform codex
```

**OpenClaw (daily automation)**
```bash
./install.sh --openclaw           # registers agents in ~/.openclaw/
# then configure cron / launchd — see plan/future.md
```

Cross-runtime skill distribution:
```bash
bash scripts/install-universal-skills.sh --runtime all --copy
# or: --runtime codex / --runtime claude-code
```

The installer shows a full component manifest before asking you to confirm. Nothing installs until you do.

## Install Locations

Each runtime installer writes to a different destination:

| Runtime | Install command | Destination |
|---------|-----------------|-------------|
| Claude Code | `./install.sh --claude-code` | repo `.claude/` or `~/.claude/`, plus `.claude-plugin/` |
| Codex | `./install.sh --codex` | `${CODEX_HOME:-~/.codex}/skills` |
| OpenClaw | `./install.sh --openclaw` | `~/.openclaw/workspace/agents` and `~/.openclaw/workspace/skills` |

Uninstall:

```bash
./uninstall.sh --claude-code
./uninstall.sh --codex
./uninstall.sh --openclaw
```

Custom Obsidian vault path (Full mode):

```bash
OBSIDIAN_VAULT="/your/vault/path" ./install.sh
```

### Enable Obsidian CLI

1. Open Obsidian → Settings → General → Command Line Interface → Enable
2. In Terminal:
```bash
obsidian-cli set-default --vault OpenClaw-Vault
obsidian-cli print-default
# Should show: OpenClaw-Vault at /Users/mac/Documents/OpenClaw-Vault

obsidian-cli create "test-note" --vault OpenClaw-Vault --content "# Hello from CLI"
```

### Post-Install: Verify openclaw.json

The installer auto-registers agents and skills. Confirm `~/.openclaw/openclaw.json` contains:

**agents.list** — four subagents:

```json
{ "id": "paper-scout",    "name": "Paper Scout",    "workspace": "~/.openclaw/workspace" },
{ "id": "paper-analyzer", "name": "Paper Analyzer", "workspace": "~/.openclaw/workspace" },
{ "id": "review-lead",    "name": "Review Lead",    "workspace": "~/.openclaw/workspace" },
{ "id": "verifier",       "name": "Verifier",       "workspace": "~/.openclaw/workspace" }
```

**maxTokens** >= 32768 (otherwise analyzer output gets truncated)

Then:

```bash
openclaw gateway restart
```

---

## Usage

### Claude Code (interactive)

```
/tr research "agentic RAG 2025" --depth B
/tr hotspots
/tr status
/tr resume ~/research/agentic-rag-2025
/tr template
```

Or natural language in any Claude Code session:
```
"Survey the latest advances in multi-agent trading"
"What's trending in AI today across GitHub, HN, and Reddit?"
"Resume my rl-market-making run"
```

### Codex

```bash
python cli.py run --topic "agentic RAG 2025" --depth B --platform codex
python cli.py status ~/research/agentic-rag-2025
python cli.py resume ~/research/agentic-rag-2025
```

Or in a Codex session read:
- `CODEX.md`
- `skills/*/SKILL.md`
- `skills/*/codex.md`
- and `agents/*/codex.md` when you need agent-specific behavior

### OpenClaw (daily automation / unattended)

```bash
# Manual trigger
openclaw agent --agent review-lead --message "Survey multi-agent trading 2025"

# Scheduled — configure in cron or launchd (see plan/future.md)
# The supervisor.py watchdog handles overnight recovery automatically
```

### CLI (scripted / CI)

```bash
python cli.py run --topic "agentic RAG 2025" --platform cli
python cli.py hotspots --platform cli
python cli.py status ~/research/agentic-rag-2025
```

### CLI Runtime & Provider Troubleshooting

- Runtime-native credentials are preferred: `--platform codex` first tries native Codex session (including Codex App), and `--platform claude-code` first tries native Claude session
- Errors containing `401 Unauthorized` or `Missing bearer`: log in the corresponding CLI (`codex login` or `claude auth login`), or configure API-key fallback
- `No model API key found`: native session is unavailable and fallback keys are not configured; set `OPENAI_API_KEY` (preferred) or `ANTHROPIC_API_KEY`
- Force provider: `export TRENDR_PROVIDER=openai` or `export TRENDR_PROVIDER=anthropic`
- Force runtime: `export TRENDR_PLATFORM=codex` (or `claude-code` / `openclaw` / `cli`)
- Alias support: `--platform claudecode` is normalized to `claude-code`

### Platform Trend Monitoring

Beyond academic papers, TrendR monitors 9 platforms in real time via Chrome CDP:

```
You: "What's trending in AI today?"

TrendR:
  → Chrome CDP automation (dedicated instance with login state)
  → Zhihu · Zhihu Tech · XHS Tech · X/Twitter
  → Reddit · YouTube · GitHub Trending · Hacker News · Product Hunt
  → Cross-platform tech trend summary
```

Start Chrome CDP instance first:
```bash
bash ~/.openclaw/workspace/scripts/start-chrome-cdp.sh
```

Log in to Zhihu, X, etc. on first use. Cookies persist in `cdp-automation` profile. See `chrome-cdp-setup` skill for details.

### Interactive Entry (`/tr`)

Type `/tr`, `/tr Topic: ...`, `/trendr`, or `trendr research ...` to enter parameterized quick mode. For precise mode, input `/b`.

**Parameterized quick mode:**
- Research topic: one-sentence problem statement (required)
- Iteration rounds: `A=1–3` / `B=3–6` / `C=6–10`
- Research depth: `A=API standard` / `B=API + Scrapling` / `C=API + Scrapling + Tavily`
- Time budget (minutes)
- Example: `Topic: RL multi-agent market making; B / B / 60`

TrendR returns a feasibility-adjusted plan with estimated completion time, then asks: `Confirm execution? (y / n)` — will not dispatch `review-lead` before explicit confirmation.

### Runtime Progress & Logs

Each run writes and refreshes:

- `run_status.json` — machine-readable status (phase, percent, started_at, eta)
- `progress.md` — human-readable progress bar (Phase 1–5)
- `logs/<RUN_ID>.log` — full run log for debugging
- `logs/latest.log` — latest run snapshot
- `logs/supervisor_<RUN_ID>.json` — overnight state (injection count, latest reason, stop reason)
- `logs/overnight_report_<RUN_ID>.md` — overnight guardian report
- `logs/overnight_report.md` — latest overnight report mirror
- `logs/watchdog.out` — watchdog background output

Default heartbeat: update at least every 5–10 minutes.
Auto-resume threshold: 10 min no activity, or 3 min phase/file mismatch.
Early-complete: when `review.md + references.bib` stable for 30 min, supervisor exits automatically.

---

## Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         User                                     │
│                Telegram / Feishu / Web / CLI                     │
└──────────────────────────┬──────────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│              OpenClaw Gateway (runs locally)                      │
│                                                                  │
│  ┌─ main agent ──────────────────────────────────────────────┐   │
│  │      Receive → Decompose → Dispatch → Synthesize           │   │
│  └──────┬──────────────┬──────────────┬──────────────────────┘   │
│         ▼              ▼              ▼              ▼           │
│  ┌────────────┐ ┌────────────┐ ┌──────────────┐ ┌──────────┐   │
│  │paper-scout │ │paper-      │ │review-lead   │ │verifier  │   │
│  │search·score│ │analyzer    │ │orchestrate   │ │citation  │   │
│  │dedup       │ │read·extract│ │write·archive │ │taxonomy  │   │
│  └────────────┘ └────────────┘ └──────────────┘ └──────────┘   │
│                                                                  │
│  ┌── Skills (executable Markdown knowledge files) ─────────┐    │
│  │  paper-scout · paper-analyzer · review-writer · verifier │    │
│  │  research-vault · trendr-watchdog                        │    │
│  │  platform-hotspots · chrome-cdp-setup                   │    │
│  └──────────────────────────┬───────────────────────────────┘   │
│                             ▼                                    │
│  ┌── v2 engine (state machine / validators / watchdog) ────┐    │
│  │  INIT→DISCOVERY→ANALYSIS→GAP_CHECK→WRITING→VERIFY→DONE  │    │
│  ├─────────────────────────────────────────────────────────┤    │
│  │  Basic:   9×Academic APIs (free, no extra deps)          │    │
│  │  Full:    +Scrapling +Nano-pdf +Context7 +Zotero         │    │
│  │  Fallback: Playwright (JS gaps / login only)             │    │
│  └─────────────────────────────────────────────────────────┘   │
└────────────┬───────────────────────────┬────────────────────────┘
             ▼                           ▼
  ┌─────────────────────┐   ┌───────────────────────────┐
  │  9 Academic APIs    │   │  Obsidian Vault            │
  │  arXiv·S2·OA·PubMed │   │  pool / cards / reviews   │
  │  CrossRef·DBLP···   │   │  daily logs               │
  └─────────────────────┘   └───────────────────────────┘
```

### v2 State Machine

```
INIT → DISCOVERY → ANALYSIS → GAP_CHECK → WRITING → VERIFY → DONE
                          ↑                          ↓
                          └────── coverage gaps ─────┘

VERIFY fail:
WRITING ← verify.json.pass=false (max 2 repair rounds)
```

### Pipeline

```
User prompt
    │
    ▼
Phase 1 · Search ────── paper-scout: 3–5 APIs parallel
    │                   → candidates.csv (40–100, scored 1–5)
    │                   → search_log.md
    ▼
Phase 2 · Deep Read ─── paper-analyzer: reads score ≥ 4
    │                   → notes/*.md (problem/method/result/limitation)
    │                   → matrix.csv (multi-dimensional comparison)
    ▼
Phase 3 · Gap Check ─── enough coverage? → Ph.4 : loop back to Ph.1
    ▼
Phase 4 · Write ──────── review-lead: full literature review
    │                   → review.md (15–25KB: taxonomy/gaps/trends)
    │                   → references.bib
    ▼
Phase 5 · Verify ──────── verifier: citation/claim/coverage/taxonomy
    │                   fail → Ph.4 (max 2 rounds) | pass → Ph.6
    ▼
Phase 6 · Persist ────── Basic: ~/research/<project>/
    │                   Full:  Obsidian paper-pool.csv (cumulative)
    │                          Obsidian papers/*.md (cards + wiki-links)
    │                          Obsidian reviews/project/ (archived)
    │                          Zotero library auto-sync
    ▼
Notify user (Telegram / Feishu)
```

### 9 Search Sources

All APIs are public and free — called via `web_fetch`, no extra MCP needed:

| # | Source | Coverage | Key Required |
|---|--------|----------|-------------|
| 1 | arXiv | CS / Math / Physics preprints | No |
| 2 | Semantic Scholar | 200M+ papers, citation graph | Recommended (free) |
| 3 | OpenAlex | 250M+ works, fully open | No |
| 4 | PubMed | 36M+ biomedical | No |
| 5 | CrossRef | 140M+ DOI-registered | No |
| 6 | DBLP | Computer science bibliography | No |
| 7 | Europe PMC | 40M+ life sciences | No |
| 8 | bioRxiv | Biology preprints | No |
| 9 | Papers with Code | ML papers + code repos | No |

Agent auto-selects 3–5 most relevant sources per topic.

### Obsidian Knowledge Base

```
[Vault]/Research/
├── _index/
│   └── paper-pool.csv          ← paper pool (cumulative across projects)
├── papers/
│   └── 2301.12345.md           ← paper cards (YAML frontmatter + wiki-links)
├── reviews/
│   └── project-name/
│       ├── review.md
│       ├── references.bib
│       └── matrix.csv
├── daily/
│   └── 2026-03-10.md           ← daily research log
└── templates/
```

Paper pool CSV tracks status: `candidate` → `analyzed` → `cited_in_review`

### Anti-Forgetting Mechanism

When using non-frontier models (e.g. MiniMax M2.5), agents may skip reading Skill files. TrendR uses 3-layer defense:

| Layer | Mechanism |
|-------|-----------|
| `AGENTS.md` | Hard rule: task description MUST include "read skills/xxx/SKILL.md first" |
| `SOUL.md` | Top warning: "⚠️ Step 1: read skills/xxx/SKILL.md" |
| `SKILL.md` | Complete copy-paste commands, not abstract instructions |

---

## Customization

All core logic lives in Skill files (Markdown) — edit directly, no code changes needed.

- **Add search sources** — edit `skills/paper-scout/SKILL.md`, add `web_fetch` block
- **Modify review structure** — edit `skills/review-writer/SKILL.md`, adjust templates/checklists
- **Modify note fields** — edit `skills/paper-analyzer/SKILL.md`, add/remove extraction dimensions
- **Switch models** — configure in `openclaw.json`:

```json
{ "model": "minimax-m2.5" }    // Low cost (~$0–1/run)
{ "model": "claude-opus-4-6" }  // High quality
{ "model": "gpt-4o" }           // Alternative
```

---

## Known Limitations

- **Not real-time**: academic APIs have rate limits (arXiv: 3s/request); full search takes minutes
- **Network policy variance**: some DNS/proxy routes domains to `198.18.x.x` (fake-ip); TrendR has fallback search but coverage may drop
- **Non-frontier model forgetting**: MiniMax M2.5 may occasionally skip Skill files despite 3-layer defense
- **Full-text reading (Basic)**: abstract only; Full mode with Nano-pdf enables PDF deep reading
- **No dual-AI review**: extensible (see paper-distill-mcp dual-review mode)
- **Stability-first scheduling**: Codex/Claude defaults to sequential execution (not full pipeline parallelism)
- **Very large end-to-end scientific orchestration**: consider [K-Dense Web](https://www.k-dense.ai)

---

## Uninstall

```bash
chmod +x uninstall.sh
./uninstall.sh
```

Your Obsidian research data and `~/research/` are preserved.

---

## Credits

- [karpathy/autoresearch](https://github.com/karpathy/autoresearch) — autonomous research loop inspiration
- [paper-distill-mcp](https://github.com/Eclipse-Cj/paper-distill-mcp) — multi-source search architecture reference
- [OpenClaw](https://openclaw.ai) — agent runtime infrastructure

## License

MIT
