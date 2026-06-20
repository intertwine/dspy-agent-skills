# Installation

Four installation paths, from easiest to most manual. All of them install the same 5 skills.

## 1. Claude Code: plugin marketplace (recommended)

From inside Claude Code:

```text
/plugin marketplace add intertwine/dspy-agent-skills
/plugin install dspy-agent-skills@dspy-agent-skills
```

The marketplace manifest lives at `.claude-plugin/marketplace.json` and the plugin at `.claude-plugin/plugin.json`. Claude Code caches the plugin under `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/` and enables it in the current project scope.

## 2. Any supported agent: `npx skills`

Use the Vercel `skills` CLI when you want one command that targets Codex, Claude Code, Cursor, OpenCode, or another supported agent:

```bash
# Preview what the CLI can discover
npx skills add intertwine/dspy-agent-skills --list

# Install all DSPy skills into this project for Codex
npx skills add intertwine/dspy-agent-skills --skill '*' -a codex -y

# Install all DSPy skills globally for Claude Code
npx skills add intertwine/dspy-agent-skills --skill '*' -a claude-code -g -y
```

The source string is important. Current `skills` CLI releases accept GitHub shorthand in `owner/repo` form, full GitHub/GitLab/git URLs, well-known HTTPS skill indexes, and local paths. They do **not** resolve the bare package-style name `dspy-agent-skills`; `npx skills add dspy-agent-skills` currently tries to clone a repository literally named `dspy-agent-skills` and fails. If the upstream CLI adds an alias for this library later, the shorter form can be documented then.

## 3. Both Claude Code and Codex: `install.sh`

Clone the repo and run the installer. Symlink mode (default) is idempotent and forwards repo edits live:

```bash
git clone https://github.com/intertwine/dspy-agent-skills
cd dspy-agent-skills
./scripts/install.sh                  # both Claude + Codex, symlinks
./scripts/install.sh --claude-only    # just Claude Code (~/.claude/skills/)
./scripts/install.sh --codex-only     # just Codex (~/.agents/skills/)
./scripts/install.sh --copy           # copy instead of symlink
./scripts/install.sh --uninstall      # remove all skills from both destinations
./scripts/install.sh --dry-run        # show what would happen
```

Restart your agent (or `/reload` in Claude Code) after installing. Skills are discovered by scanning `~/.claude/skills/` (Claude) and `~/.agents/skills/` (Codex) for any directory containing a `SKILL.md`.

## 4. Manual

### Claude Code

```bash
cp -R skills/* ~/.claude/skills/
# or per-project:
mkdir -p .claude/skills && cp -R skills/* .claude/skills/
```

### Codex CLI

```bash
cp -R skills/* ~/.agents/skills/
# or per-repo:
mkdir -p .agents/skills && cp -R skills/* .agents/skills/
```

Codex also scans `.agents/skills/` walking up from cwd to repo root, so project-scoped installs work.

## Verifying the install

```bash
# Automated check (validates each skill is present and has a SKILL.md)
./scripts/install.sh --verify

# Or check a single target
./scripts/install.sh --verify --claude-only
./scripts/install.sh --verify --codex-only

# Manual check
ls -la ~/.claude/skills/ | grep dspy-
ls -la ~/.agents/skills/ | grep dspy-
```

In Claude Code, the auto-invocation test:

> "Use dspy to build a simple QA program."

The agent should pull in `dspy-fundamentals` automatically and mention it by name.

In Codex, invoke explicitly with `$dspy-fundamentals` or let the description match auto-select it.

## Requirements

- **For the skills themselves**: nothing beyond Claude Code or Codex CLI.
- **For running the end-to-end examples under `examples/`**: Python 3.10+, `uv` or `pip`, DSPy `3.3.0b1` (the current 3.3.x pre-release) for current local runs, `python-dotenv`, task-specific extras like `rank-bm25`/`pydantic`, and an `OPENROUTER_API_KEY` loaded from `.env`. DSPy 3.3 made `numpy` an optional extra — add `dspy[numpy]` if your task code imports NumPy-backed paths. Historical committed artifacts stay labeled with the DSPy version that produced them.
- **For running the smaller skill-local `example_*.py` smoke tests**: any LM provider that matches the example's `--model` string is fine (for example `OPENAI_API_KEY` with `openai/...` models).
- **For the `dspy-rlm-module` examples**: [Deno](https://deno.land) installed (required by DSPy's default PythonInterpreter / Pyodide WASM sandbox).

## Reproducing the tested DSPy 3.3.0b1 environment

`dspy==3.3.0b1` is a pre-release, so installers won't pick it up unless you pin it
explicitly (pip) or allow pre-releases (uv):

```bash
python -m pip install "dspy==3.3.0b1"
```

If you prefer `uv`, the exact command path we validated for this repo's example runs is:

```bash
env -u UV_EXCLUDE_NEWER uv run --prerelease=allow --with 'dspy==3.3.0b1' --with cryptography --with python-dotenv python -c 'import dspy; print(dspy.__version__)'
```

Why the extra flags? `--prerelease=allow` is required because 3.3.0b1 is a beta;
without it `uv run --with dspy` resolves the 3.2.1 stable wheel. `UV_EXCLUDE_NEWER`
(seen on an earlier refresh as a global `7 days` policy) can likewise hide recent
releases. The `--with cryptography` flag installs a working `cryptography` wheel on
environments whose system build is unusable. If your `uv` commands unexpectedly
resolve an older DSPy:

- unset `UV_EXCLUDE_NEWER` for that command, as above
- add `--prerelease=allow` so the beta is eligible
- or fall back to `python -m pip install "dspy==3.3.0b1"` in a local virtualenv

Maintainers can verify the exact API surface this pack teaches with:

```bash
env -u UV_EXCLUDE_NEWER uv run --prerelease=allow --with 'dspy==3.3.0b1' --with cryptography python scripts/check_dspy_surface.py --expected-version 3.3.0b1
```

The surface check is version-aware: run against 3.2.1 it validates the common
surface; against 3.3.x it additionally validates the 3.3 additions (ReActV2, the
structured LM exception hierarchy, native tool-call primitives, the typed LM
boundary, and RLM sandbox serialization).

## Upgrading

With the marketplace install: `/plugin update dspy-agent-skills`.

With `install.sh --link`: `git pull` is enough; symlinks see the new content immediately.

With `--copy` or manual install: re-run the installer or `cp -R` again.
