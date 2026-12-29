#!/usr/bin/env python3
"""SessionStart hook adapter for the official adm plugin (Claude Code & Antigravity).

Detects whether the active workspace belongs to an adm domain model (.adm/model.adm).
When no model is present, exits silently so non-adm workspaces incur zero context cost.
When a model is present, dynamically reads `adm prompt` and `adm brief` from the local
`adm` binary (never duplicating core rules inside the plugin).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

COMMAND_TIMEOUT_SECONDS = 10
DOCS_GETTING_STARTED_URL = "https://agentdomainmodel.io/docs/getting-started/"
INSTALL_UNIX_CMD = (
    "curl -LsSf https://raw.githubusercontent.com/agentdomainmodel/adm/main/install.sh | sh"
)
INSTALL_WINDOWS_CMD = (
    "irm https://raw.githubusercontent.com/agentdomainmodel/adm/main/install.ps1 | iex"
)


def parse_stdin_payload() -> dict:
    """Read optional JSON payload from stdin; fail open on empty or malformed input."""
    if sys.stdin is None or sys.stdin.isatty():
        return {}
    try:
        raw = sys.stdin.read()
    except OSError:
        return {}
    if not raw or not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def resolve_start_dir(payload: dict, host: str) -> Path:
    """Determine the workspace directory from the host hook payload or process CWD."""
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        return Path(cwd).expanduser()

    if host == "antigravity":
        workspace_paths = payload.get("workspacePaths")
        if isinstance(workspace_paths, list):
            for entry in workspace_paths:
                if isinstance(entry, str) and entry.strip():
                    return Path(entry).expanduser()

    return Path.cwd()


def find_model_root(start_dir: Path) -> Path | None:
    """Walk upward from start_dir to locate the nearest enclosing `.adm/model.adm`."""
    try:
        current = start_dir.resolve()
    except OSError:
        current = start_dir

    if current.is_file():
        current = current.parent

    while True:
        if (current / ".adm" / "model.adm").is_file():
            return current
        parent = current.parent
        if parent == current:
            return None
        current = parent


def resolve_adm_binary() -> str | None:
    """Find the local `adm` executable on PATH or common user install directories."""
    env_bin = os.environ.get("ADM_BIN", "").strip()
    if env_bin and os.path.isfile(env_bin) and os.access(env_bin, os.X_OK):
        return env_bin

    found = shutil.which("adm")
    if found:
        return found

    home = Path.home()
    binary_name = "adm.exe" if os.name == "nt" else "adm"
    candidates = [
        home / ".local" / "bin" / binary_name,
        home / ".cargo" / "bin" / binary_name,
        Path("/opt/homebrew/bin") / binary_name,
        Path("/usr/local/bin") / binary_name,
    ]
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def run_adm(adm_bin: str, args: list[str]) -> tuple[int, str, str]:
    """Run an `adm` subcommand safely with a short timeout."""
    try:
        proc = subprocess.run(
            [adm_bin, *args],
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)


def build_context_message(model_root: Path) -> str:
    """Build the session-start context block for a detected adm model root."""
    adm_bin = resolve_adm_binary()
    if not adm_bin:
        return (
            f"[adm plugin] Detected an adm domain model at `{model_root}/.adm/model.adm`, "
            "but the `adm` CLI was not found on PATH.\n"
            f"Install `adm` (`{INSTALL_UNIX_CMD}` on macOS/Linux, or `{INSTALL_WINDOWS_CMD}` "
            f"on Windows) and restart the session. Guide: {DOCS_GETTING_STARTED_URL}\n"
        )

    prompt_rc, prompt_out, prompt_err = run_adm(adm_bin, ["prompt"])
    if prompt_rc != 0 or not prompt_out.strip():
        ver_rc, ver_out, _ = run_adm(adm_bin, ["--version"])
        detected = ver_out.strip() if ver_rc == 0 and ver_out.strip() else "unknown version"
        detail = (prompt_err or prompt_out).strip().splitlines()
        hint = f" ({detail[0]})" if detail else ""
        return (
            f"[adm plugin] Detected `{model_root}/.adm/model.adm`, but `adm prompt` failed "
            f"on `{detected}`{hint}.\n"
            f"Upgrade `adm` to v0.3+ ({DOCS_GETTING_STARTED_URL}) so session context "
            "injects automatically.\n"
        )

    brief_rc, brief_out, brief_err = run_adm(adm_bin, ["--root", str(model_root), "brief"])
    parts = [prompt_out.rstrip()]
    if brief_rc == 0 and brief_out.strip():
        parts.append(brief_out.rstrip())
    else:
        err_text = (brief_err or brief_out or f"exit code {brief_rc}").strip()
        parts.append(
            f"[adm plugin] `adm --root {model_root} brief` failed (exit {brief_rc}). "
            f"Inspect and fix `.adm/model.adm` before relying on model state:\n{err_text}"
        )

    return "\n\n".join(parts) + "\n"


def emit(host: str, message: str | None) -> None:
    """Emit the session-start payload in the host's native format."""
    if host == "antigravity":
        if not message:
            print("{}")
            return
        print(
            json.dumps(
                {
                    "injectSteps": [
                        {
                            "systemMessage": {
                                "systemMessage": message,
                            }
                        }
                    ]
                },
                ensure_ascii=False,
            )
        )
        return

    if message:
        sys.stdout.write(message)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="adm SessionStart hook adapter")
    parser.add_argument(
        "--host",
        choices=("claude", "antigravity"),
        required=True,
        help="Target host output format",
    )
    args = parser.parse_args(argv)

    try:
        payload = parse_stdin_payload()
        start_dir = resolve_start_dir(payload, args.host)
        model_root = find_model_root(start_dir)
        if model_root is None:
            emit(args.host, None)
            return 0
        message = build_context_message(model_root)
        emit(args.host, message)
        return 0
    except Exception:
        # Fail open so a hook error never blocks a user session.
        emit(args.host, None)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
