<div align="center">

# Claude Code Wrapped

**Spotify Wrapped for Claude Code — your year in review, in one local page.**
Deduplicated tokens, API-equivalent cost, prompt cache savings, models, projects, tools, working hours, calendar heatmap, coding personality, and a privacy-safe PNG share card — built from the logs already on your machine.

[![Live Demo](https://img.shields.io/badge/Live_Demo-Interactive_Report-c8603f?style=for-the-badge)](https://andreagiro102-blip.github.io/claude-wrapped/demo.html)
[![Release](https://img.shields.io/github/v/release/andreagiro102-blip/claude-wrapped?style=for-the-badge&color=2f4858)](https://github.com/andreagiro102-blip/claude-wrapped/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/andreagiro102-blip/claude-wrapped/ci.yml?style=for-the-badge&label=tests)](https://github.com/andreagiro102-blip/claude-wrapped/actions)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-c8603f?style=for-the-badge)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-2f4858?style=for-the-badge)](#development)
[![MIT License](https://img.shields.io/badge/license-MIT-8aa39b?style=for-the-badge)](LICENSE)

![demo](assets/demo.gif)

<sub>Report made from <a href="demo/make_demo_logs.py">generated demo logs</a>. ▶ <a href="assets/demo.mp4">Full-quality video</a> · 🌐 <a href="https://andreagiro102-blip.github.io/claude-wrapped/demo.html">Try the interactive live demo</a></sub>

</div>

---

## Quick start

One command, zero third-party dependencies. You only need Python 3.9+:

```bash
# uvx (recommended: runs instantly without installing)
uvx --from git+https://github.com/andreagiro102-blip/claude-wrapped claude-wrapped

# pipx
pipx run --spec git+https://github.com/andreagiro102-blip/claude-wrapped claude-wrapped

# plain pip
pip install git+https://github.com/andreagiro102-blip/claude-wrapped
claude-wrapped
```

It reads `~/.claude/projects`, prints a concise terminal recap, writes **`claude-wrapped.html`** in the current folder, and opens it in your browser. The report is 100% self-contained (no network calls, fonts embedded) with **Light & Dark editorial themes**, interactive hover tooltips, a one-click **Share Card** PNG exporter, and **Save as PDF**:

```bash
claude-wrapped --year 2026 --pdf        # also writes claude-wrapped.pdf via headless Chrome, Edge or Chromium
```

## Privacy-safe Share Card

Click **Share Card** in the report header to export a **1200×630** (X / LinkedIn / Reddit) or **1080×1350** (Stories) PNG card in Paper or Ink theme, or copy a clean text recap. **Project folder names and prompts are never included on the share card.**

<p align="center">
  <img src="assets/share-card.png" width="760" alt="Claude Code Wrapped 2026 privacy-safe PNG share card showing deduplicated tokens, API-equivalent cost, active days, coding personality, and monthly rhythm">
</p>

## What's inside

| | |
|---|---|
| **Tokens & API-equivalent cost** | Total deduplicated tokens split into input, output, cache read and cache write, plus what the same usage would cost at Anthropic API list prices and your average pace per active day |
| **Coding personality** | *The Night Owl*, *The Early Bird*, *The Weekend Warrior*, *The Orchestrator*, *The Marathoner*, *The Delegator*, *The Streak Keeper*, *The Polyglot*, or *The Builder* — with the stat that earned it |
| **Rhythm & streaks** | Month-by-month (or day-by-day for short periods), busiest day, longest streak, longest session, and active hours |
| **Calendar heatmap** | GitHub-style daily activity grid for the entire period, shaded by cost or tokens |
| **Clock & week** | Your peak coding hour and favourite weekday |
| **Prompt caching** | Cache hit rate and how much prompt caching saved you |
| **Models** | Opus, Fable, Sonnet, and Haiku usage (including Claude 5.5 / 5 / 4.x and long-context tiers) and how much each model cost |
| **Projects & tools** | Your top projects and which tools Claude reached for (`Bash`, `Read`, `Edit`, `Grep`…) |
| **Dark mode, Share Card & PDF** | Instant light/dark editorial toggle, offline Canvas PNG share card (landscape & portrait), and print-ready A4 PDF export |

<details><summary><b>See a full report screenshot</b></summary>
<br><img src="assets/report.png" width="600" alt="Full Claude Code Wrapped report (demo data)">
</details>

## Options

| Flag | What it does |
|---|---|
| `--year 2026` | Only one calendar year |
| `--since 2026-10-01` / `--until ...` | Any custom date range |
| `--hide-projects` | Shows "Project 1, 2..." instead of folder names. **Use it before sharing the full HTML** |
| `--json` | Prints the raw stats as JSON instead of HTML, for your own scripts or dashboards |
| `--prices prices.json` | Adds or overrides model prices: `{"model-id": [input, output, cache_read]}` (or optional 4th `cache_write`) in $ per million tokens |
| `-o file.html` | Output path |
| `--pdf [file.pdf]` | Also save an A4 PDF using locally installed Chrome, Edge, Chromium or Brave (`CLAUDE_WRAPPED_BROWSER` to pick one) |
| `--no-open` | Don't open the browser automatically |
| `--claude-dir PATH` | Another Claude Code config folder (also respects `CLAUDE_CONFIG_DIR`) |

## Why the numbers differ from other Claude Code usage tools

Claude Code writes **one assistant message as several log lines** (one per thinking / text / `tool_use` block) and repeats the same `usage` on every line. Tools that sum every line inflate tokens and cost by **2–3×**. Claude Code Wrapped:

- **Deduplicates messages by `message.id`** and keeps the most complete usage
- **Deduplicates tool calls and prompts** that a resumed session copies into a new log file
- **Counts as prompts only what you actually typed** — tool results, slash commands, task notifications, and `[Request interrupted` markers are excluded
- **Measures active hours** without pauses longer than 15 minutes, so a terminal left open overnight does not inflate your coding time
- **Prices cache writes accurately**: `1.25×` input for the 5-minute TTL, `2×` for the 1-hour TTL, plus long-context tiers (e.g. `claude-haiku-5-5` over 100K input tokens)
- **Never guesses a price**: a model missing from the table is shown as *unpriced*, with its tokens still counted

The cost is an **API-equivalent** figure. With a Claude Pro or Max subscription you don't pay it — it shows what your subscription usage would have cost on the API.

## Only seeing the last 30 days?

By default Claude Code **deletes transcripts older than 30 days**. To keep a full year for next December, add this to `~/.claude/settings.json`:

```json
{ "cleanupPeriodDays": 365 }
```

The CLI automatically reminds you about this when the setting is missing.

## Privacy

- Runs **100% locally**. No network calls, no Anthropic API keys, no telemetry.
- Message text is never read into the report. Only timestamps, token counts, model names, tool names and project folder names are used.
- The **Share Card** never includes project names, and `--hide-projects` strips folder names from the full HTML report too.

## FAQ

**Does Claude Code Wrapped work with Claude Pro and Max subscriptions?**
Yes. It reads your local `~/.claude/projects` transcripts regardless of plan and calculates the API-equivalent value of your usage.

**How do I try it without my own logs?**
Open the [interactive live demo](https://andreagiro102-blip.github.io/claude-wrapped/demo.html) in your browser, or run locally on synthetic logs:

```bash
python demo/make_demo_logs.py demo/fake-claude
python -m claude_wrapped --claude-dir demo/fake-claude --year 2026
```

**Also using Google Antigravity?**
Check out the sister project: **[Antigravity Wrapped](https://github.com/andreagiro102-blip/antigravity-wrapped)** ([live demo](https://andreagiro102-blip.github.io/antigravity-wrapped/)) — built with the same zero-dependency accuracy and editorial design for `~/.gemini/antigravity`.

## Development

No dependencies, Python standard library only.

```bash
git clone https://github.com/andreagiro102-blip/claude-wrapped
cd claude-wrapped
python -m unittest discover -s tests -t .     # unit tests on synthetic logs
python -m claude_wrapped                       # run from source
```

```
claude_wrapped/
  scan.py       reads the logs and deduplicates messages, tool calls and prompts
  pricing.py    API list prices (update this when new models ship)
  stats.py      aggregates everything into the numbers in the report
  archetype.py  picks your coding personality
  render.py     self-contained HTML with inline SVG charts, dark mode & Canvas share card
  pdf.py        HTML -> A4 PDF with a local headless Chromium
  fonts/        Fraunces, Inter, JetBrains Mono (latin subsets, embedded in the report)
```

Contributions are welcome, especially **prices for new models** (`pricing.py`) and **new personalities** (`archetype.py`).

## License

MIT. Unofficial project, not affiliated with or endorsed by Anthropic.
The embedded fonts are under the SIL Open Font License 1.1, see [`claude_wrapped/fonts/OFL.txt`](claude_wrapped/fonts/OFL.txt).
