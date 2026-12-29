---
name: adopt-adm
description: >-
  Adopt adm (Agent Domain Model) into a new or existing workspace or codebase,
  separate domain rules and settled facts from existing CLAUDE.md/AGENTS.md/GEMINI.md
  files, and establish a thin closed harness contract and open-world operating
  protocol with the user. Use when introducing adm to a project, restructuring an
  existing workspace around adm, or aligning harness files after installing the
  adm plugin.
---

# Adopt `adm` in a Workspace

Follow this workflow to introduce **`adm` (Agent Domain Model)** into a new or existing workspace cleanly, without losing work or mixing domain state with runtime harness rules.

This skill orchestrates **workspace diagnosis, harness restructuring, and open-world alignment**. It intentionally does **not** duplicate `.adm` syntax or modeling rules—always read those live from the installed `adm` binary.

---

## 1. Safety Gate (Before Changing Any File)

Adopting `adm` often splits instruction files, restructures notes, and retires duplicate documents. Protect existing work first:

1. **Inside a Git repository**:
   - Run `git status`. If there are uncommitted changes, stop and ask the user to commit or stash them before proceeding.
   - Recommend working on a dedicated branch (e.g., `adm-adoption`) or confirming a clean rollback commit.
2. **Outside Git**:
   - Recommend initializing a local repository (`git init` + initial commit) so every migration edit is reversible.
   - If the user prefers not to use Git, agree on an external backup copy or a **non-destructive two-phase cutover**: build `.adm/model.adm` and instances first, pass `adm check`, and archive or remove superseded originals only after explicit user review.

---

## 2. Verify `adm` and Read Built-in Guides

1. Check `adm --version`.
   - If `adm` is not installed (or older than `v0.3`), offer to install or upgrade it using the official installer:
     - macOS / Linux: `curl -LsSf https://raw.githubusercontent.com/agentdomainmodel/adm/main/install.sh | sh`
     - Windows (PowerShell): `irm https://raw.githubusercontent.com/agentdomainmodel/adm/main/install.ps1 | iex`
2. Run **`adm prompt`** and **`adm guide modeling`** (and open `adm guide modeling evolution`, `judgment`, or `syntax` as the task needs).
   - Follow the live binary's guidance for Work Closure, entity boundaries, media selection, and syntax—never invent `.adm/model.adm` syntax from memory.

---

## 3. Diagnose the Workspace into Four Realms

Inspect existing notes, docs, project layout, and instruction files (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.agents/rules/`, `.cursor/rules/`) and classify everything into **four distinct realms**:

1. **Closed World (`.adm/model.adm` + `adm_instances/`)**: Settled domain vocabulary, agent-neutral standing rules (`Policy`, `Invariant`), activities, and confirmed present state.
2. **Reality / Subjects**: Permanent targets of the work—source code (`src/`), build/CI configs, canonical product docs, servers, or external systems.
   - **Software codebase boundary**: Never duplicate facts already canonical in code, compilers, git history, CI workflows, or contributor `README.md`/`docs/`. Close only the **semantic and operational layer around the code** (environments, devices, irreversible design decisions, operational policies, fork/compatibility constraints).
   - Small, short-lived libraries may not need `adm` at all—say so honestly if a short `CLAUDE.md`/`AGENTS.md` is enough.
3. **Open World (Two Positive Axes)**:
   - **Flow & Handoff**: Cross-session active progress, waiting states (external or decision waiting), handoffs, and temporary working artifacts.
   - **Exploration & Margin**: Pre-conceptual open questions, hypotheses, investigation notes, and rough drafts.
4. **Closed Harness Contract (`CLAUDE.md` / `AGENTS.md` / `GEMINI.md`)**: Thin, persistent meta-contract wrapping the workspace—never an append-only `MEMORY.md` or prose log.

### Splitting Existing Instruction Files (Litmus Test)

Apply this test to every rule and fact in existing `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, or `.agents/rules/`:

> *"Would this still hold if we switched coding agents or handed the work to a human?"*

- **Yes (domain rule or settled fact)** → Move into `.adm/model.adm` (stripping agent names and IDE/UI phrasing) or `adm_instances/`, and **delete the duplicate** from the instruction file.
- **No (runtime/tool constraint or session convention)** → Keep concisely in the closed harness file (e.g., non-interactive `sudo` limits, sandbox rules, agreed open-world protocol).
- **Pending TODOs, scratch notes, prose memory** → Move out of the instruction file into the agreed open world (or delete if obsolete).

---

## 4. Design the Open-World Operating Protocol with the User

Never force a fixed task-tracker schema or mandatory folder layout (`tasks/`, `work/`, etc.). Inspect how the workspace *already* handles ongoing work, then agree with the user on **both open-world axes** (*Flow & Handoff* and *Exploration & Margin*) across three decisions:

1. **Discovery**: Where does a stateless next session look to resume active/waiting work or find exploratory drafts?
2. **Cleanup & Promotion**: When are finished working artifacts removed or archived, and when do recurring patterns graduate into the closed model?
3. **Git Boundary & One-Way Dependency**: Are local working folders git-tracked or `.gitignore`d? Always enforce **one-way dependency (`Open → Closed`)**—open-world notes may cite `Entity/id`, while closed declarations and instances must never depend on ephemeral open-world files.

Offer concrete patterns matched to the workspace's existing habits as starting choices (never mandatory):

- **Pattern A — Issue Tracker / Git-Driven** *(software codebases & team repos)*: Use existing GitHub Issues, PRs, Linear, or working branches for *Flow & Handoff*, and a `.gitignore`d local folder (e.g., `.work/`) for local scratch and *Exploration*.
- **Pattern B — Lightweight Local Area** *(ops, docs, research, or personal workspaces without a tracker)*: Use a small local folder (e.g., `work/` with an active/waiting index or per-topic subfolders) and delete or archive items once settled.
- **Pattern C — Existing Notes / Journal Habit**: Keep the user's existing `notes/` or journal folder for live flow and exploration after extracting settled facts and standing rules into the closed model, adding explicit cleanup and one-way boundary rules.

Record the agreed protocol in **3–6 concise lines** inside the closed harness file (`CLAUDE.md` / `AGENTS.md` / `GEMINI.md`)—never inside `.adm/model.adm`.

---

## 5. Session Wiring (Plugin-First, Avoid Duplicate Hooks)

- Because the official **`adm` plugin** already registers a `SessionStart` hook that dynamically injects `adm prompt` and `adm brief` whenever `.adm/model.adm` is present, **do not add a duplicate project-local hook** in `.claude/settings.json` or `.agents/hooks.json` unless the user specifically wants repo-level wiring for collaborators who do not use the plugin.
- Add a single fallback line in the closed harness file so sessions without the plugin still know how to connect:
  > *"This workspace uses `adm` (`.adm/model.adm`). If `adm prompt` and `adm brief` were not injected at session start (or after compaction), run both before acting."*

---

## 6. Propose, Apply, Verify, and Clean Up

1. **Propose before editing**: Present to the user and wait for explicit approval on:
   - The lean target `.adm/model.adm` backbone (grounded in `adm guide modeling`),
   - What moves out of existing instruction files vs. what stays in the thin closed harness contract,
   - The agreed open-world operating protocol (3–6 lines), and
   - Which existing files will be migrated or later retired.
2. **Apply**: Run `adm init`, write `.adm/model.adm` and confirmed present-state instances, and update the closed harness file.
3. **Verify**: Run `adm check` (must pass with **0 errors**) and `adm brief`, then confirm that starting a fresh session injects `adm prompt` and `adm brief` automatically via the plugin hook.
4. **Confirm cleanup**: Ask the user explicitly before deleting or archiving superseded original files so no conflicting duplicates remain.
