# adm Plugin

Official plugin for [adm (Agent Domain Model)](https://agentdomainmodel.io) supporting **Claude Code** and **Antigravity**.

`adm` stays provider-neutral—the core binary never edits `CLAUDE.md`, `AGENTS.md`, or IDE hook configs. This plugin bridges `adm` into your coding agent with two thin components:

1. **Automatic `SessionStart` context injection**: When a workspace contains `.adm/model.adm` (including subdirectories), runs the local `adm` binary to inject `adm prompt` and `adm brief` dynamically at session start (and on resume/compaction in Claude Code). Non-`adm` workspaces stay silent with zero context cost.
2. **`adopt-adm` workspace adoption skill**: Guides the agent through pre-adoption safety checks, reading `adm prompt` and `adm guide modeling` live from your `adm` binary, separating existing workspaces and `CLAUDE.md`/`AGENTS.md` into four clean realms (Closed World, Reality, Open World, Closed Harness Contract), and agreeing on an open-world operating protocol matched to your existing habits.

## Prerequisites

Install the `adm` CLI (`v0.3+`):

```sh
# macOS & Linux
curl -LsSf https://raw.githubusercontent.com/agentdomainmodel/adm/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/agentdomainmodel/adm/main/install.ps1 | iex
```

See [Getting Started](https://agentdomainmodel.io/docs/getting-started/) for prebuilt archives, checksums, and building from source.

## Installation

### Claude Code

In Claude Code (`2.1.275+`), install in one step:

```text
/plugin install adm --marketplace agentdomainmodel/plugin
```

Or via the CLI:

```sh
claude plugin marketplace add agentdomainmodel/plugin
claude plugin install adm@adm
```

### Antigravity

```sh
agy plugin install https://github.com/agentdomainmodel/plugin
```

## Using the Plugin

- **Existing `adm` workspaces**: Open a new session in any directory containing `.adm/model.adm` (or a subdirectory of one). `adm prompt` and `adm brief` are injected automatically.
- **Adopting `adm` in a new or existing workspace**: Ask your agent to adopt `adm` (or invoke the `adopt-adm` skill directly, e.g. `/adm:adopt-adm` in Claude Code).

## Design Principles & Scope

- **Zero rule duplication**: This plugin never embeds static copies of `adm prompt` or `adm guide`—context always comes directly from your installed `adm` binary so guidance stays aligned with your engine version.
- **Local-only and open-standard**: Makes no network calls, adds no always-on rules to non-`adm` projects, and has no dependency on `adm hub` or any external service.
- **No imposed task schema**: `adopt-adm` designs your open-world protocol around your existing tools (GitHub Issues/PRs, Linear, branches, local folders, or existing notes).

## Verification (Contributors)

```sh
claude plugin validate .
claude plugin validate .claude-plugin/marketplace.json
agy plugin validate . --strict
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](./LICENSE).
