"""Unit tests for scripts/session-start.py."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "session-start.py"


def make_fake_adm(directory: Path, body: str) -> Path:
    binary = directory / "adm"
    binary.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return binary


def run_hook(
    host: str,
    payload: dict | str | None = None,
    *,
    cwd: Path | None = None,
    env_overrides: dict[str, str | None] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.pop("ADM_ROOT", None)
    env.pop("ADM_BIN", None)
    if env_overrides:
        for key, value in env_overrides.items():
            if value is None:
                env.pop(key, None)
            else:
                env[key] = value

    stdin_text = ""
    if isinstance(payload, dict):
        stdin_text = json.dumps(payload)
    elif isinstance(payload, str):
        stdin_text = payload

    return subprocess.run(
        [sys.executable, str(SCRIPT), "--host", host],
        input=stdin_text,
        capture_output=True,
        text=True,
        cwd=str(cwd) if cwd else str(REPO_ROOT),
        env=env,
        check=False,
    )


class SessionStartHookTests(unittest.TestCase):
    def test_no_model_is_silent_for_claude(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = run_hook("claude", {"cwd": tmp})
            self.assertEqual(res.returncode, 0)
            self.assertEqual(res.stdout, "")

    def test_no_model_returns_empty_json_for_antigravity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = run_hook("antigravity", {"cwd": tmp})
            self.assertEqual(res.returncode, 0)
            self.assertEqual(json.loads(res.stdout), {})

    def test_injects_prompt_and_brief_for_claude_and_subdirectory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            sub = root / "nested" / "dir"
            (root / ".adm").mkdir(parents=True)
            (root / ".adm" / "model.adm").write_text("model demo (Demo) {}\n", encoding="utf-8")
            sub.mkdir(parents=True)

            bin_dir = Path(tmp) / "bin"
            bin_dir.mkdir()
            fake_adm = make_fake_adm(
                bin_dir,
                'if [ "$1" = "prompt" ]; then echo "# PROMPT"; exit 0; fi\n'
                'if [ "$1" = "--root" ] && [ "$3" = "brief" ]; then echo "# BRIEF $2"; exit 0; fi\n'
                "exit 1",
            )

            res = run_hook(
                "claude",
                {"cwd": str(sub)},
                env_overrides={"ADM_BIN": str(fake_adm)},
            )
            self.assertEqual(res.returncode, 0)
            self.assertIn("# PROMPT", res.stdout)
            self.assertIn(f"# BRIEF {root.resolve()}", res.stdout)

    def test_injects_strict_protojson_for_antigravity_via_workspace_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            (root / ".adm").mkdir(parents=True)
            (root / ".adm" / "model.adm").write_text("model demo (Demo) {}\n", encoding="utf-8")

            bin_dir = Path(tmp) / "bin"
            bin_dir.mkdir()
            fake_adm = make_fake_adm(
                bin_dir,
                'if [ "$1" = "prompt" ]; then printf "Line1\\nLine2"; exit 0; fi\n'
                'if [ "$1" = "--root" ] && [ "$3" = "brief" ]; then echo "Brief OK"; exit 0; fi\n'
                "exit 1",
            )

            res = run_hook(
                "antigravity",
                {"workspacePaths": [str(root)]},
                env_overrides={"ADM_BIN": str(fake_adm)},
            )
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            self.assertEqual(list(data.keys()), ["injectSteps"])
            msg = data["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Line1\nLine2", msg)
            self.assertIn("Brief OK", msg)

    def test_missing_adm_binary_shows_install_hint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            (root / ".adm").mkdir(parents=True)
            (root / ".adm" / "model.adm").write_text("model demo (Demo) {}\n", encoding="utf-8")

            # Use a fake HOME and empty PATH so no real adm binary is discovered.
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            res = run_hook(
                "claude",
                {"cwd": str(root)},
                env_overrides={"PATH": "", "HOME": str(fake_home)},
            )
            self.assertEqual(res.returncode, 0)
            self.assertIn("not found on PATH", res.stdout)
            self.assertIn("install.sh", res.stdout)

    def test_old_adm_binary_without_prompt_shows_upgrade_hint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            (root / ".adm").mkdir(parents=True)
            (root / ".adm" / "model.adm").write_text("model demo (Demo) {}\n", encoding="utf-8")

            bin_dir = Path(tmp) / "bin"
            bin_dir.mkdir()
            fake_adm = make_fake_adm(
                bin_dir,
                'if [ "$1" = "--version" ]; then echo "adm 0.2.0"; exit 0; fi\n'
                'echo "unknown subcommand prompt" >&2; exit 2',
            )

            res = run_hook(
                "antigravity",
                {"cwd": str(root)},
                env_overrides={"ADM_BIN": str(fake_adm)},
            )
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            msg = data["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("adm 0.2.0", msg)
            self.assertIn("Upgrade `adm` to v0.3+", msg)

    def test_brief_error_still_injects_prompt_and_surfaces_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            (root / ".adm").mkdir(parents=True)
            (root / ".adm" / "model.adm").write_text("broken syntax\n", encoding="utf-8")

            bin_dir = Path(tmp) / "bin"
            bin_dir.mkdir()
            fake_adm = make_fake_adm(
                bin_dir,
                'if [ "$1" = "prompt" ]; then echo "# PROMPT"; exit 0; fi\n'
                'echo "parse error line 1" >&2; exit 1',
            )

            res = run_hook(
                "claude",
                {"cwd": str(root)},
                env_overrides={"ADM_BIN": str(fake_adm)},
            )
            self.assertEqual(res.returncode, 0)
            self.assertIn("# PROMPT", res.stdout)
            self.assertIn("parse error line 1", res.stdout)


if __name__ == "__main__":
    unittest.main()
