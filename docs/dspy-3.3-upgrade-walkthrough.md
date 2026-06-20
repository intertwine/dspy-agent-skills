# Walkthrough: Upgrading dspy-agent-skills to the DSPy 3.3.x line

A shareable narrative of the `v0.2.3 → v0.3.0` upgrade that retargets this skill
pack from DSPy 3.2.x to the DSPy 3.3.x line (validated against the `3.3.0b1`
pre-release). It covers what changed in DSPy, what we changed in the repo, how we
verified it, and how you can reproduce the validation.

## TL;DR

- **Target:** DSPy `3.3.0b1` — the current latest release (2026-05-28). It is a
  pre-release, so validation pins it explicitly with `--prerelease=allow`.
- **Compatibility preserved:** the API surface these skills teach runs on both
  `3.3.0b1` and `3.2.1` stable. The maintainer surface check is version-aware.
- **Headline DSPy 3.3 changes:** a structured LM exception hierarchy, `ReActV2`
  (native tool calling), a typed LM boundary, `SandboxSerializable` for RLM, a
  `gepa[dspy]==0.1.1` backend (GEPA result internals changed), and a slimmer base
  install (`numpy` is now an optional extra).
- **Result:** 123 tests pass; surface check passes on both DSPy lines; all 7 skill
  examples and 3 end-to-end examples dry-run under `3.3.0b1`.

## The delta: DSPy 3.2.1 → 3.3.0b1

| Area | 3.2.1 | 3.3.0b1 | Impact on this pack |
|---|---|---|---|
| LM errors | provider/LiteLLM exceptions propagate | normalized into `dspy.DSPyError` → `dspy.LMError` hierarchy + `dspy.is_retryable_lm_error` | New guidance: catch `dspy.LMError`, not raw provider errors |
| `ContextWindowExceededError` | top-level | retained, re-parented under `LMInvalidRequestError` | Existing custom-backend guidance reconciled |
| ReAct | `dspy.ReAct` only | adds experimental `dspy.ReActV2` (native tool calls, parallel calls, preserved IDs); v1 not deprecated | New cheatsheet row + example |
| LM boundary | LiteLLM-shaped | typed `dspy.LMRequest`/`dspy.LMResponse`, `BaseLM.forward_contract`, key-safe `dump_state` | Custom-backend reference updated |
| RLM sandbox | JSON-able values | `dspy.SandboxSerializable` protocol for richer objects | New RLM note |
| GEPA backend | `gepa[dspy]==0.0.27` | `gepa[dspy]==0.1.1`; `detailed_results` per-instance fields (`val_subscores`, `best_outputs_valset`, `per_val_instance_best_candidates`) keyed by instance id; `best_candidate` returns a `Module`; `candidates` stays `list[Module]` | GEPA reference corrected |
| Base install | `numpy` direct dep | `numpy` optional (`dspy[numpy]`); `asyncer`/`xxhash`/`typeguard` dropped | Install notes added |
| GEPA `__init__` | — | unchanged | No constructor changes |
| Python | 3.10+ | 3.10+ | Unchanged |

A pre-existing documentation bug was also fixed: the GEPA reference taught
`detailed_results.candidate_programs` and `reflection_traces`, which were never
real `DspyGEPAResult` fields (not even in 3.2.1). The real field is `candidates`.

## What we changed in the repo

1. **Version retargeting** — README badge/validation/compat/version, all five
   `SKILL.md` + `reference.md`, `plugin.json`, `marketplace.json`, `CLAUDE.md`,
   `AGENTS.md`, `docs/installation.md`, `docs/usage.md`. Bumped to `v0.3.0`.
2. **`dspy-fundamentals`** — a `ReActV2` cheatsheet row, a "Catch DSPy's structured
   LM errors" section (catch `dspy.LMError`, branch on `dspy.is_retryable_lm_error`),
   typed-LM-boundary notes for custom `BaseLM` backends, and a numpy-optional note.
3. **`dspy-gepa-optimizer`** — the `gepa[dspy]==0.1.1` result-internals note, the
   `candidates` correction, and the corrected construction gotcha (`reflection_lm`
   **or** `instruction_proposer`).
4. **`dspy-rlm-module`** — documented `dspy.SandboxSerializable`.
5. **New example** — `skills/dspy-fundamentals/example_reactv2.py`, a dry-run-capable
   demo of the headline feature, registered in `docs/usage.md`.
6. **`scripts/check_dspy_surface.py`** — now version-aware: it validates the common
   surface always, and the 3.3 additions (ReActV2, the exception hierarchy +
   `is_retryable_lm_error`, the native tool-call primitives, the typed LM boundary,
   `SandboxSerializable`, and `DspyGEPAResult.candidates`) when run against DSPy ≥ 3.3.
7. **Tests** — updated the version-coupled assertions and added new guards: the
   surface-script 3.3 probes, a scoped guard against stale GEPA `detailed_results`
   fields, and a guard that fundamentals teaches the structured LM errors.

Example artifacts under `examples/` were intentionally left as historical runs
(labeled by the DSPy version that produced them) rather than re-benchmarked, matching
the repo's existing policy.

## How we worked: fan-out + adversarial review loop

This upgrade was run as a multi-agent loop:

1. **Recon + delta research** — introspected the live `3.3.0b1` wheel and ran a
   primary-source research pass over the GitHub release notes, tags, and `dspy.ai`
   docs to produce a cited delta report.
2. **Adversarial plan review** — a reviewer agent stress-tested the plan against the
   actual repo and tests. It caught real traps: `example_bettertogether.py` uses
   `candidate_programs` legitimately (a `BetterTogether` result, *not* a GEPA result,
   so it must not be renamed); several test assertions are version-pinned and must
   flip in lockstep with the docs; and the GEPA stale-field guard had to be scoped so
   it would not flag this very walkthrough.
3. **Implementation + adversarial code review** — applied the plan, then iterated the
   diff and the validation suite until green.

## Reproduce the validation

```bash
# 1. Full validation suite (no API key, no DSPy install needed)
uv run --with pytest python -m pytest tests/ -v        # 123 passed

# 2. Version-aware API surface check against the 3.3.x pre-release
env -u UV_EXCLUDE_NEWER uv run --prerelease=allow \
    --with 'dspy==3.3.0b1' --with cryptography \
    python scripts/check_dspy_surface.py --expected-version 3.3.0b1

# 3. Same check against 3.2.1 stable (3.3 probes auto-skip)
env -u UV_EXCLUDE_NEWER uv run --with 'dspy==3.2.1' --with cryptography \
    python scripts/check_dspy_surface.py

# 4. Dry-run every example under 3.3.0b1
for f in skills/*/example_*.py; do
  env -u UV_EXCLUDE_NEWER uv run --prerelease=allow \
      --with 'dspy==3.3.0b1' --with cryptography python "$f" --dry-run
done
```

Notes:

- `dspy==3.3.0b1` is a pre-release, so plain `uv run --with dspy` resolves the
  `3.2.1` stable wheel; `--prerelease=allow --with 'dspy==3.3.0b1'` is required to
  exercise the 3.3.x surface.
- `--with cryptography` is only needed on environments whose system `cryptography`
  build is unusable (its native binding can panic on import); it installs a working
  wheel that takes precedence.

## Migration tips for DSPy 3.3 users

- Replace `except litellm.<Error>` around LM calls with `except dspy.LMError` and use
  `dspy.is_retryable_lm_error(e)` for retry decisions.
- If you read GEPA `detailed_results`, note `best_candidate` now returns a compiled
  `Module` and the per-instance fields (`val_subscores`, `best_outputs_valset`) are
  keyed by validation-instance id; `candidates` stays `list[Module]`.
- If your task code imports NumPy-backed paths, install `dspy[numpy]`.
- Try `dspy.ReActV2` when your LM supports native tool calling; keep `dspy.ReAct` for
  models/adapters that do not.
