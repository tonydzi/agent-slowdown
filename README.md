# agent-slowdown

Finds out why your computer crawls when several AI coding agents (Claude Code, Codex, Cursor) run at once, and fixes the parts that can be fixed.

**Who it's for:** anyone running two or more coding agents on one Mac, Linux or Windows machine.
**What you get:** a plain list of what eats your memory (for example 40 copies of one helper), and safe ways to stop it.

## Quick start
1. Install Python 3.9 or newer.
2. Run `pipx run agent-slowdown` in a terminal. (Or `pip install agent-slowdown`, then `agent-slowdown`.)
3. Read the sections it prints: "Biggest groups" (what eats memory), "MCP copies", "Orphans" (leftover processes), "Desktop apps" and, on Linux, "Linux memory limit".

**Done when:** you see a table of programs grouped by name with memory and copy counts. The default run is read-only and stops nothing. Its exit code is `1` when it found something (for example orphans or duplicate copies): that is a finding, not a crash.

> Want an AI agent to do it for you? Paste this to Claude Code / Codex / Cursor:
> "Read the 'For AI agents' section of https://github.com/tonydzi/agent-slowdown and set it up for me."

## For AI agents

### Preconditions
- Python 3.9 or newer on macOS, Linux or Windows. No third-party dependencies.
- `pipx` for the one-shot run, or `pip`. No accounts, keys or network access needed at run time.
- Ask the human before: using `--kill`, editing `~/.claude/settings.json`, changing any MCP config.

### Install
```bash
pipx install agent-slowdown     # keeps the command on PATH (needed for the guard hook)
# or: pip install agent-slowdown
# from a clone instead: pip install .
```

### Configure
- Optional guard hook: run `agent-slowdown guard --print-config`, show the JSON block to the human, and only with their approval merge it into `~/.claude/settings.json`.
- Optional allow list for daemons that must never be flagged as orphans: add part of the command line to the `allow.txt` path that `agent-slowdown orphans` prints.

### Verify
```bash
agent-slowdown --version                # prints 0.1.1 (or newer)
agent-slowdown guard --test "find /"    # prints "BLOCK: ..." and exits 2
agent-slowdown guard --test "ls src"    # prints "allow" and exits 0
agent-slowdown                          # read-only report
```
Report exit codes (the worst code of all sections wins): `0` nothing found, `1` found something, `2` a check could not judge (process list unreadable, protected services unknown, or no cgroup v2 on Linux), `3` config file unreadable. The code can still be `0` or `1` when only some config files are unreadable, so also look for `unreadable:` lines in the report.
From a clone, the test suite: `PYTHONPATH=src python -m unittest discover -s tests -t .` (99 tests, OK; some are skipped on Windows). In Windows PowerShell: `$env:PYTHONPATH='src'; python -m unittest discover -s tests -t .`.

### Uninstall / rollback
```bash
pipx uninstall agent-slowdown   # or: pip uninstall agent-slowdown
```
Also remove the guard hook entry from `~/.claude/settings.json` if you added it.

### Rules for the agent
- Never pass `--kill` without showing the orphan list to the human and getting a yes.
- Never add Defender exclusions or edit an MCP config on your own.
- Report what the tool printed. Do not call a machine clean if an exit code was 2 or 3, or if the report has an `unreadable:` line.
- Nothing here needs secrets. Do not send the output anywhere outside the conversation.

## Details

**Your Mac or PC crawls when Claude Code, Codex, Cursor and Antigravity run side by side. This finds out why, and fixes the parts that can be fixed.**

`top` makes this hard to see. It lists one row per process, so forty 90 MB copies of the same helper rarely reach the first screen. This tool sums by name.

```bash
pipx run agent-slowdown
```

Or `pip install agent-slowdown`, then run `agent-slowdown`. Python 3.9+, no dependencies, macOS, Linux and Windows. That command is read-only: nothing is stopped or changed unless you pass `--kill`.

```text
== Biggest groups ==
  memory  copies  cpu%  name
  3.8 GB      10    15  claude
  2.3 GB      31     4  ChatGPT

== Orphans ==
Orphaned agent helpers (parent gone, older than 60 min): 3, 3 MB
  29462    1 MB     0  82.9h  /bin/zsh -c source ~/.claude/shell-snapshots/snapshot-zsh-1...
```

Those three were real, found on our own machine: wait loops left by dead sessions, still polling every 15 seconds for a file that would never appear, 88 hours later.

## Seven causes, what helps, and how sure we are

| # | Cause | Command | What helps | Status |
|---|-------|---------|------------|--------|
| 1 | A stdio MCP server starts a copy in every session | `agent-slowdown mcp` | Remove it, or run one shared HTTP server | Fix works, measured |
| 2 | Helpers outlive the session that started them | `agent-slowdown orphans` | Stop those whose parent and session both died | Fix works, read the list before `--kill` |
| 3 | The agent runs `find /` or `rg x ~` | `agent-slowdown guard` | A hook that refuses it before it starts | Fix works, live in Claude Code |
| 4 | Electron and desktop apps grow | `agent-slowdown apps` | Restart the app. **There is no other cure** | Report only |
| 5 | The Linux memory limit is silently off | `agent-slowdown memlimit` | Start Claude in a user scope | Fix works, measured on Linux |
| 6 | Spotlight and antivirus scan agent folders | `agent-slowdown exclusions` | `.noindex` folders; Defender exclusions are your call | Spotlight measured, Defender not |
| 7 | Dozens of hooks start a process each on every tool call, prompt and session start | `agent-slowdown hooks` | One dispatcher per event that runs guards in-process; drop shell wrappers, npx and duplicates | Fix works, measured; the command reads configs and never runs your hooks |

Details and numbers: [MCP copies](docs/01-mcp-copies.md) · [orphans](docs/02-orphans.md) · [broad searches](docs/03-broad-searches.md) · [desktop apps](docs/04-desktop-apps.md) · [Linux memory limit](docs/05-linux-memory-limit.md) · [indexers](docs/06-indexers.md) · [hooks](docs/07-hooks.md)

## The one that costs the most

```text
one stdio MCP server, 26 sessions on a 32 GB Mac:      84 processes, 2.0 GB
one stdio MCP server, 56 sessions on a Windows box:   176 processes, 7.0 GB
the same kind of server over HTTP, any session count:   1 process,  42 MB
```

Summed memory over-counts pages shared between copies. The copy count is exact.

There is no lazy flag for this in Claude Code. Deferred tools do not save the process, because it has already started by then. Lazy means the server is not in the always-on config. The other half of the fix, running one shared server that survives reboots, has its own repository: [mcp-daemon-diet](https://github.com/tonydzi/mcp-daemon-diet).

## Stop broad searches before they start

The hook needs the command to stay on your PATH, so install it first:

```bash
pipx install agent-slowdown
agent-slowdown guard --print-config
```

Paste the result into `~/.claude/settings.json`. Blocked commands exit 2, and the agent reads the reason and retries with a narrower path. It reads the command as text and never runs it. It is a seatbelt against the accidental command, not a sandbox.

## What this does not do

- It does not make your agents faster. It removes what is slowing the machine down around them.
- It cannot shrink a desktop app's memory.
- It has no idea how many agents your machine can take. Nobody has a good number; our rough figure is 1 to 1.5 GB per active session with all its helpers.
- Windows process reading runs in CI, but we have used `orphans --kill` on macOS and Linux test processes only.

Exit codes: `0` nothing found, `1` found something, `2` a check could not judge (process list unreadable, protected services unknown, or no cgroup v2 on Linux), `3` a config file could not be read. A check that could not look says so in its output. The code alone is not enough: if only some config files are unreadable, it can still be `0` or `1`, and the report lists those files as `unreadable`.

## Who made this

Built while running a fleet of coding agents across several machines, and paying for each of these lessons with a frozen computer. Claude wrote most of it. Codex and GLM reviewed it and found real bugs, which are fixed. Measurements are ours unless linked.

If it found something on your machine, an issue with the output helps more than a star.

TonyDzi, Palo Alto AI Research Lab · second brain, agent coordination, persistent memory: [github.com/tonydzi](https://github.com/tonydzi) · WhatsApp +1 341 222 9178

MIT license.

<!-- READ-WITH-AI:START (generated by read_with_ai.py - do not hand-edit) -->

### READ THIS WITH AI

One click and an agent reads the repo, pulls out the patterns and helps you apply them to your own work.

<a href="https://chatgpt.com/codex?prompt=Read%20this%20repo%3A%20https%3A%2F%2Fgithub.com%2Ftonydzi%2Fagent-slowdown%20%28%E2%80%9Cagent-slowdown%E2%80%9D%20-%20Why%20parallel%20Claude%20Code%2C%20Codex%2C%20Cursor%20and%20Antigravity%20sessions%20make%20your%20machine%20crawl%3A%20per-session%20MCP%20copies%2C%20orphaned%20helpers%2C%20broad%20searches%2C%20and%20what%20actually%20helps%29.%20Work%20out%20what%20problem%20it%20actually%20solves%2C%20pull%20out%20the%20reusable%20patterns%20and%20help%20me%20apply%20them%20to%20my%20own%20setup.%20Start%20by%20asking%20what%20I%20am%20working%20on."><img alt="Codex - open" src="https://img.shields.io/badge/Codex-open-000000?style=for-the-badge&logo=openai&logoColor=white"></a> <a href="https://chatgpt.com/?q=Read%20this%20repo%3A%20https%3A%2F%2Fgithub.com%2Ftonydzi%2Fagent-slowdown%20%28%E2%80%9Cagent-slowdown%E2%80%9D%20-%20Why%20parallel%20Claude%20Code%2C%20Codex%2C%20Cursor%20and%20Antigravity%20sessions%20make%20your%20machine%20crawl%3A%20per-session%20MCP%20copies%2C%20orphaned%20helpers%2C%20broad%20searches%2C%20and%20what%20actually%20helps%29.%20Work%20out%20what%20problem%20it%20actually%20solves%2C%20pull%20out%20the%20reusable%20patterns%20and%20help%20me%20apply%20them%20to%20my%20own%20setup.%20Start%20by%20asking%20what%20I%20am%20working%20on."><img alt="ChatGPT - open" src="https://img.shields.io/badge/ChatGPT-open-10a37f?style=for-the-badge&logo=openai&logoColor=white"></a> <a href="https://claude.ai/new?q=Read%20this%20repo%3A%20https%3A%2F%2Fgithub.com%2Ftonydzi%2Fagent-slowdown%20%28%E2%80%9Cagent-slowdown%E2%80%9D%20-%20Why%20parallel%20Claude%20Code%2C%20Codex%2C%20Cursor%20and%20Antigravity%20sessions%20make%20your%20machine%20crawl%3A%20per-session%20MCP%20copies%2C%20orphaned%20helpers%2C%20broad%20searches%2C%20and%20what%20actually%20helps%29.%20Work%20out%20what%20problem%20it%20actually%20solves%2C%20pull%20out%20the%20reusable%20patterns%20and%20help%20me%20apply%20them%20to%20my%20own%20setup.%20Start%20by%20asking%20what%20I%20am%20working%20on."><img alt="Claude - open" src="https://img.shields.io/badge/Claude-open-d97757?style=for-the-badge&logo=anthropic&logoColor=white"></a>

<details>
<summary>Copy the prompt (works in any agent: Gemini, Grok, a local model, your own CLI)</summary>

```text
Read this repo: https://github.com/tonydzi/agent-slowdown (“agent-slowdown” - Why parallel Claude Code, Codex, Cursor and Antigravity sessions make your machine crawl: per-session MCP copies, orphaned helpers, broad searches, and what actually helps). Work out what problem it actually solves, pull out the reusable patterns and help me apply them to my own setup. Start by asking what I am working on.
```

</details>

<sub>— TonyDzi, Palo Alto AI Research Lab · second brain, agent coordination, persistent memory: github.com/tonydzi</sub>

<!-- READ-WITH-AI:END -->

---

<!--ecosystem-map:start-->

## 🧩 One piece of a working system

This repository is one piece lifted out of a live operation: one engineer running operations,
an AI cofounder, and a fleet of machines that reach consensus with each other and wake the
human only for money or the irreversible. It was extracted after it survived production,
not written as a demo — and it runs on its own: nothing here phones home to the rest.

**See how the whole thing fits together → [SYSTEM.md](https://github.com/tonydzi/tonydzi/blob/main/SYSTEM.md)**

**Want your machine in the fleet? → [Join the fleet](https://github.com/tonydzi/join-the-fleet)** (15 minutes, one link, no account with us)

<!--ecosystem-map:end-->

## AI contributors

This project is built by a human + AI team, and the git log says so: Claude writes most of
the code, Codex and Grok review it, Gemini feeds the research. Each is credited on a commit
**only if its output changed that commit's content** — no decorative credits. Lab-wide
policy, one source for every repo: [AI-CONTRIBUTORS.md](https://github.com/tonydzi/.github/blob/main/AI-CONTRIBUTORS.md).
