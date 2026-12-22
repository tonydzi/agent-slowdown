"""Print indexer and antivirus steps for agent folders. Applies nothing.

Excluding a folder from your antivirus is a security decision, so it stays yours: this
module only prints what to run and what it costs you.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

AGENT_DIRS = (".claude", ".codex", ".cursor", ".gemini", ".antigravity", ".cache/claude",
              ".npm/_npx", ".cache/uv", ".cache/puppeteer")


def existing(home: Path) -> List[Path]:
    return [home / rel for rel in AGENT_DIRS if (home / rel).is_dir()]


def indexer_warnings(project: Path, platform: str) -> List[str]:
    """Flag likely pressure without walking the tree or querying system settings."""
    if platform not in ("darwin", "win32"):
        return []
    caches = ("_scratch", "node_modules", ".venv")
    found = [name for name in caches if (project / name).is_dir()]
    if platform == "darwin":
        if any(part.startswith(".") or part.endswith(".noindex") for part in project.parts):
            return []
        found = [name for name in found if not name.startswith(".")]
        if found:
            return ["Spotlight may index these folders in the current project: " + ", ".join(found),
                    "  A .metadata_never_index file did not help in our macOS 26 test.",
                    "  A .noindex parent folder did."]
    elif found:
        return ["Defender may scan these folders in the current project: " + ", ".join(found),
                "  Check real-time protection in PowerShell (read-only):",
                "  Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, AMRunningMode"]
    return []


def render(home: Path) -> str:
    dirs = existing(home)
    lines = ["macOS Spotlight",
             "  Dot folders such as ~/.claude were not indexed in our test, so there is usually",
             "  nothing to exclude there. Your repositories and worktrees are the heavy part.",
             "  A folder whose name ends in .noindex was skipped: keep worktrees in ~/agents.noindex/",
             "  A .metadata_never_index file did NOT stop indexing on macOS 26.",
             "  For an existing folder: System Settings > Spotlight > Search Privacy (older macOS:",
             "  Siri & Spotlight > Spotlight Privacy).",
             "  See docs/06-indexers.md for what we measured.",
             "",
             "Windows Defender (run in an elevated PowerShell, each line is your decision):"]
    for path in dirs or [home / ".claude"]:
        rel = str(path.relative_to(home)).replace("/", "\\")
        lines.append('  Add-MpPreference -ExclusionPath "$env:USERPROFILE\\%s"' % rel)
    lines += ['  Add-MpPreference -ExclusionPath "<your repositories folder>"',
              "",
              "Note: an excluded folder is not scanned, so anything an agent downloads there is not",
              "scanned either. That is a real security trade-off. We have not measured these commands",
              "ourselves; the speed-up figures in the docs come from other people's reports."]
    warnings = indexer_warnings(Path.cwd(), sys.platform)
    return "\n".join(warnings + [""] + lines if warnings else lines)
