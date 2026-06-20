# Changelog

## v0.3.0 — 2026-06-20

### DSPy 3.3.x upgrade (validated against the 3.3.0b1 pre-release)

Retargets the pack from the DSPy 3.2.x line to the 3.3.x line. DSPy 3.3.0b1 (released 2026-05-28) is the current latest release; it is a pre-release, so validation pins it explicitly. The taught surface remains compatible with 3.2.1 stable — the version-aware surface check validates the common surface on both and the 3.3 additions on 3.3+.

#### What changed in DSPy 3.3 (delta vs. 3.2.1)

- **Structured LM exception hierarchy.** Provider/LiteLLM failures are normalized into `dspy.DSPyError` → `dspy.LMError` and subclasses (`LMRateLimitError`, `LMTimeoutError`, `LMServerError`, `LMAuthError`, `LMInvalidRequestError`, …), plus `dspy.is_retryable_lm_error`. `dspy.ContextWindowExceededError` is retained, now re-parented under `LMInvalidRequestError`. Breaking: code catching raw `litellm.*`/provider exceptions must now catch `dspy.LMError`.
- **`dspy.ReActV2`** — experimental ReAct rebuilt around native tool calling (`tools: list[Callable | Tool]`, parallel tool calls, preserved provider call IDs). `dspy.ReAct` (v1) is not deprecated and coexists.
- **Typed, provider-neutral LM boundary** — `dspy.LMRequest`/`dspy.LMResponse`, `BaseLM.forward_contract` (`"legacy"`/`"typed_lm"`), `BaseLM.dump_state()` strips API keys, `BaseLM.load_state(allow_custom_lm_class=...)`.
- **`dspy.SandboxSerializable`** — custom objects (e.g. DataFrames) can cross into the RLM Pyodide sandbox.
- **GEPA backend bumped to `gepa[dspy]==0.1.1`.** In `detailed_results`, the per-validation-instance fields (`val_subscores`, `best_outputs_valset`, `per_val_instance_best_candidates`) are now keyed by instance id, and `best_candidate` returns a compiled `Module` (its 3.2.1 type hint said `dict[str, str]`); `candidates` stays `list[Module]`. The GEPA `__init__` signature is unchanged.
- **Slimmer base install** — `numpy` is now an optional extra (`dspy[numpy]`); `asyncer`/`xxhash`/`typeguard` dropped as direct deps. Minimum Python unchanged (3.10+).

#### Repo changes

- Retargeted README, all five `SKILL.md` + `reference.md`, manifests, `CLAUDE.md`, `AGENTS.md`, and `docs/{installation,usage}.md` from DSPy 3.2.x to 3.3.x (validation pinned to 3.3.0b1).
- `dspy-fundamentals`: added a `dspy.ReActV2` cheatsheet row, a "Catch DSPy's structured LM errors" section, the typed-LM-boundary notes, and the numpy-optional install note; reconciled the existing `ContextWindowExceededError` guidance with the new hierarchy.
- `dspy-gepa-optimizer`: documented the `gepa[dspy]==0.1.1` result-internals change, corrected a pre-existing doc bug (the reference taught `candidate_programs`/`reflection_traces`, which were never real `DspyGEPAResult` fields — the field is `candidates`), and fixed the construction gotcha to "`reflection_lm` **or** `instruction_proposer`".
- `dspy-rlm-module`: documented `dspy.SandboxSerializable`.
- Added `skills/dspy-fundamentals/example_reactv2.py` (dry-run-capable) for the headline 3.3 feature and registered it in `docs/usage.md`.
- `scripts/check_dspy_surface.py`: now version-aware — validates the common surface always and the 3.3 additions (ReActV2, exception hierarchy + `is_retryable_lm_error`, `Tool`/`ToolCall`/`ToolCalls`, `LMRequest`/`LMResponse`, `SandboxSerializable`, `DspyGEPAResult.candidates`) when run against DSPy ≥ 3.3. `--expected-version` is now optional.
- New regression guards: surface-script 3.3 probes, a scoped guard against stale `detailed_results.candidate_programs`/`reflection_traces` in GEPA docs, and a guard that fundamentals teaches `dspy.LMError`/`is_retryable_lm_error`/`ReActV2`. Updated the version-coupled assertions (installation doc, README, agent-maintainer docs) to 3.3.0b1.
- Bumped version to `0.3.0` in `plugin.json`, `marketplace.json`, and `README.md`.
- Example artifacts under `examples/` are intentionally kept as historical runs (labeled by the DSPy version that produced them); they were not re-benchmarked for this release.

### Validation

- `uv run --with pytest python -m pytest tests/ -v` -> 123 passed
- `env -u UV_EXCLUDE_NEWER uv run --prerelease=allow --with 'dspy==3.3.0b1' --with cryptography python scripts/check_dspy_surface.py --expected-version 3.3.0b1` -> passed (common + 3.3.x)
- Same surface check against `dspy==3.2.1` -> passed (common; 3.3 probes correctly skipped)
- All 7 skill examples + 3 end-to-end examples executed via `--dry-run` under DSPy 3.3.0b1
- Environment note: on this box the system `cryptography` rust binding panics on import, so validation runs add `--with cryptography` to install a working wheel.

## v0.2.3 — 2026-05-25

### DSPy 3.2.1 refresh

- Retargeted install and maintainer validation guidance from exact DSPy `3.2.0` to current `3.2.1`, while keeping committed example artifacts labeled by the DSPy version that produced them.
- Added `scripts/check_dspy_surface.py` to validate the live DSPy API surface taught by the skills (`GEPA`, `BetterTogether`, `Evaluate`, `LM`, `SIMBA`, `Embedder`, `configure_cache`, and current primitives).
- Updated GEPA guidance for current upstream best practices: train-heavy GEPA splits, GPT-5-class reflection model shape, literal-dict metric mismatch, supported `component_selector` strings, and when to try `dspy.SIMBA`.
- Tightened the evaluation-harness reference around DSPy 3.2.1 semantics: GEPA-compatible five-argument metric signatures and aggregation-safe metric return shapes.
- Added production cache guidance for `dspy.configure_cache(restrict_pickle=True)`, project-local `DSPY_CACHEDIR`, and provider-side prompt caching.

### Validation

- `uv run --with pytest python -m pytest tests/ -v` -> 114 passed
- `env -u UV_EXCLUDE_NEWER uv run --with dspy==3.2.1 python scripts/check_dspy_surface.py` -> passed

## v0.2.2 — 2026-05-25

### Test suite hardening

- Extended regression guards (`.overall_score`, dict metrics, stale RLM defaults, stale BetterTogether API) to cover `articles/**/*.md` in addition to `skills/` and `docs/`. Uses recursive glob for parity with the `skills/**` pattern.
- Added version consistency test: asserts `plugin.json`, `marketplace.json`, and `README.md` all carry the same version string. Regex is anchored to the `## Version` heading to avoid false matches on changelog or prose mentions.
- Added `reference.md` presence test: every skill directory must ship a `reference.md` for progressive disclosure.
- Moved `_ANTIPATTERN_MARKERS` and `_is_antipattern_context()` above Rule 1 so both Rule 1 (`.overall_score`) and Rule 2 (dict metrics) share the same anti-pattern context check. Added `"enforces"` marker to allow meta-references that describe prohibitions. Dropped the overly broad `"no "` marker — `"enforces"` alone covers the article line that triggered it.
- Test count: 87 → 105.

### Example artifacts

- Re-ran `examples/01-rag-qa` as a clean DSPy 3.1.3 vs 3.2.0 comparison on the same model pair; the current clean DSPy 3.2.0 result is `80.47 -> 100.00`.
- Kept `examples/03-invoice-extraction` on its historical DSPy 3.1.3 artifact after a clean probe: the 3.1.3 GEPA run was stopped before completion after finding a `0.944` candidate, and the 3.2.0 baseline on the same model pair already reached `0.944`.
- Updated README, examples index, and per-example `version_comparison.{md,json}` files so the published docs describe the clean comparison path and no longer depend on `.venv-dspy313` / `.venv-dspy320` state.

### New content

- Created `skills/dspy-advanced-workflow/reference.md` — the only skill that was missing one. Covers step-by-step failure modes, `auto` level selection, plateau debugging, export format tradeoffs, `BetterTogether` chaining, and sub-skill cross-references.
- GEPA constructor snippet marked as a subset with pointer to the full surface in `dspy-gepa-optimizer/reference.md`.
- `reflection_minibatch_size` guidance annotated with symptom context (plateau vs. oscillation) to avoid contradicting the advice in the GEPA optimizer reference.

### Installer

- Added `--verify` flag to `scripts/install.sh`: validates each expected skill exists at the destination, checks symlink targets or directory presence, and reports pass/fail per skill.
- Updated `docs/installation.md` verification section to reference `--verify`.

### Validation

- `uv run --with pytest python -m pytest tests/ -v` -> 108 passed
- Live reruns/probes:
  - `examples/01-rag-qa` -> `80.47 -> 100.00` with `openrouter/mistralai/ministral-3b-2512`
  - `examples/03-invoice-extraction` -> clean probe recorded `0.944` baseline under DSPy 3.2.0; historical artifact retained

## v0.2.1 — 2026-04-28

### Installation

- Documented the supported Vercel `skills` CLI install path: `npx skills add intertwine/dspy-agent-skills`.
- Clarified that current `skills` CLI releases do not resolve the bare package-style source `dspy-agent-skills`; that would require an upstream source alias.
- Fixed `dspy-evaluation-harness` frontmatter so strict YAML parsers used by `npx skills` discover all five skills.
- Added a regression guard for inline YAML frontmatter values containing `: `, which can make strict parsers skip a skill.

## v0.2.0 — 2026-04-21

DSPy 3.2.x refresh for the skill pack. This release candidate moves the skills, references, manifests, and regression guards from DSPy 3.1.x assumptions to the real DSPy 3.2.0 surface, while adding a concrete example for the biggest new optimizer-facing capability.

### Highlights

- Retargeted the repo from DSPy 3.1.x / 3.1.3 to DSPy 3.2.x / 3.2.0 across README, skill docs, manifests, and maintainer guidance.
- Added `skills/dspy-gepa-optimizer/example_bettertogether.py`, a dry-run-capable example of DSPy 3.2.0's generalized `dspy.BetterTogether(metric=..., bootstrap=..., gepa=...)` API.
- Updated `dspy-fundamentals` to document 3.2.x type-mismatch warnings, `warn_on_type_mismatch=False`, and the new `dspy.BaseLM` capability/`ContextWindowExceededError` guidance for custom backends.
- Updated `dspy-rlm-module` for DSPy 3.2.0's `max_output_chars=10_000` default and kwargs-only tool dispatch.
- Updated `dspy-gepa-optimizer` to explain the new BetterTogether chaining model while keeping plain GEPA as the default recommendation.
- Added a regression guard against stale BetterTogether constructor guidance and flipped the RLM default guard to the 3.2.0 value.
- Refreshed `examples/01-rag-qa` and `examples/02-math-reasoning` with clean DSPy 3.2.0 live reruns, and added per-example `version_comparison.{md,json}` files to make the old-vs-new story explicit.
- Kept `examples/03-invoice-extraction` on its historical DSPy 3.1.3 artifact, with the 3.2.0 probe sweep documented instead of forcing a misleading saturated or unstable rerun.
- Validated the install path end to end, including `scripts/install.sh --dry-run`, a temp-`HOME` install, and new guidance for `UV_EXCLUDE_NEWER` when `uv` hides DSPy 3.2.0.

### Validation

- `uv run --with pytest python -m pytest tests/ -v` → full suite passed
- All 6 skill examples executed via `--dry-run` under DSPy 3.2.0
- All 3 end-to-end examples executed via `--dry-run` under DSPy 3.2.0
- Live reruns under DSPy 3.2.0:
  - `examples/01-rag-qa` → `75.77 -> 100.00` with `openrouter/mistralai/ministral-3b-2512`
  - `examples/02-math-reasoning` → `85.00 -> 93.33` with `openrouter/mistralai/ministral-3b-2512`
  - `examples/03-invoice-extraction` → probe sweep recorded saturation or instability; historical artifact retained
- `scripts/install.sh --dry-run` and a temp-`HOME` install both matched the documented dual-target install flow
- During release prep, local `uv run --with dspy` still resolved DSPy `3.1.3` on this machine, so the 3.2.0 smoke tests were run in an isolated environment installed from the official 3.2.0 wheel.

## v0.1.0 — 2026-04-19

First published release. Synthesis and correction of the initial `PLAN.md` draft into a spec-compliant pack that installs cleanly in Claude Code and Codex CLI.

### Skills

- `dspy-fundamentals` — Signatures, Modules, Predict/ChainOfThought/ReAct/ProgramOfThought, save/load
- `dspy-evaluation-harness` — rich-feedback metrics, `dspy.Evaluate`, multi-axis scoring
- `dspy-gepa-optimizer` — full `dspy.GEPA` API (all 22 constructor params)
- `dspy-rlm-module` — `dspy.RLM` long-context / recursive REPL usage
- `dspy-advanced-workflow` — orchestrated end-to-end pipeline

### Corrections to the original PLAN.md draft

| Draft | Correction | Source |
|---|---|---|
| `from dspy.optimizers import GEPA` | `import dspy; dspy.GEPA(...)` (or `from dspy.teleprompt import GEPA`) | https://dspy.ai/api/optimizers/GEPA/overview/ |
| Used `dspy.TypedPredictor` + Pydantic | Use `dspy.Predict` with Pydantic-typed fields (TypedPredictor superseded) | https://dspy.ai/api/modules/Predict/ |
| `dspy.configure(lm=dspy.LM("openai/gpt-5"))` — speculative | Kept `openai/gpt-4o` as default; `DSPY_MODEL` env override | https://dspy.ai/api/models/LM/ |
| GEPA constructor params incomplete (~6 listed) | All 22 params documented with defaults | https://dspy.ai/api/optimizers/GEPA/overview/ |
| `dspy.RLM` args incomplete | Added `max_llm_calls`, `max_output_chars`, `interpreter`; noted Deno requirement | https://dspy.ai/api/modules/RLM/ |
| `dspy.Evaluate(return_all_scores=...)` | `num_threads`, `display_table`, `provide_traceback`, `save_as_csv/json` (the real kwargs) | https://dspy.ai/api/evaluation/Evaluate/ |
| SKILL.md frontmatter used `triggers`, `version`, `dspy-compatibility` | Removed — Claude Code ignores them; version lives in plugin.json. Use `description` + `when_to_use` for auto-invocation | https://code.claude.com/docs/en/skills.md |
| Relied on `npx skillfish add ...` installer | Replaced with official `/plugin marketplace add` path + `scripts/install.sh` for dual-target | https://code.claude.com/docs/en/plugin-marketplaces.md, https://developers.openai.com/codex/skills |
| Single-format distribution | Added `.claude-plugin/{plugin.json, marketplace.json}` + Codex `~/.agents/skills/` support | — |

### Validation / discovered issues

- GEPA asserts `reflection_lm is not None` at **construction time**, not compile — documented as a pitfall in the GEPA skill, and dry-run examples now pass a stub `dspy.LM(...)`.
- 34 tests now cover: SKILL.md frontmatter (spec fields only, kebab-case names, length limits, filename case), plugin/marketplace JSON schemas, and example Python AST parsing.
- All four example scripts execute offline via `--dry-run` against real DSPy 3.1.x.

### Distribution

- Claude Code marketplace manifest (`.claude-plugin/marketplace.json`)
- Claude Code plugin manifest (`.claude-plugin/plugin.json`)
- `scripts/install.sh` for direct install into `~/.claude/skills/` and `~/.agents/skills/` (symlink or copy, idempotent, `--uninstall` supported)

### End-to-end examples

Three validated showcases under `examples/`, each with committed baseline vs. GEPA-optimized numbers:

- `examples/01-rag-qa/` — RAG with citations. GLM 4.5 Air (32B): **81.15 → 100.00 (+18.85)**, 1 mutation accepted.
- `examples/02-math-reasoning/` — multi-step arithmetic. Liquid LFM 2.5 (1.2B): **45.00 → 70.00 (+25.00)**, 5 mutations accepted.
- `examples/03-invoice-extraction/` — Pydantic-typed invoice records. Liquid LFM 2.5 (1.2B): **0.833 → 0.931 (+0.098)**, 5 mutations accepted.

Each example ships `pipeline.py` (module + Signature + metric), `run.py` (CLI: `--dry-run` / `--baseline` / `--optimize` / `--eval`), data JSONL, and `results.{json,md}` from the author's run. Default models are all free on OpenRouter.

### Lessons discovered during validation (baked into the skills)

1. **GEPA metric return must be `dspy.Prediction(score, feedback)`, not a dict.** DSPy's parallel evaluator cannot sum dict-typed outputs (`TypeError: int + dict`). Every example's metric uses the Prediction shape.
2. **GEPA requires `reflection_lm` at construction time**, not at `.compile()`. A cheap stub `dspy.LM(...)` is sufficient for dry-runs (construction is a no-op network-wise).
3. **GEPA state pickling needs cloudpickle** when signatures/modules are dynamic (e.g., typed Pydantic outputs). Pass `gepa_kwargs={"use_cloudpickle": True}`.
4. **`from __future__ import annotations` breaks Pydantic-typed DSPy signatures** — DSPy receives a `ForwardRef` string instead of the actual type. Ex03's pipeline deliberately omits the future import.
5. **`reflection_minibatch_size` matters more than you'd expect.** With small minibatches and high baseline accuracy, GEPA keeps sampling all-correct subsets and the reflection LM is never called. Raise to 6–8 when baseline > 0.7.
6. **Modern 8B+ open models saturate simple extraction and grade-school math**. The math and invoice examples use Liquid 1.2B to create real headroom; stronger models produce baseline ≥ 0.95 and GEPA correctly no-ops.

### GEPA naming correction (v0.1.0 follow-up)

GEPA stands for **Genetic-Pareto**, per the [paper](https://arxiv.org/abs/2507.19457) and every primary source. An earlier version of `skills/dspy-gepa-optimizer/SKILL.md` used the expansion "Genetic-Evolutionary Prompt Adaptation", which turns out to be an LLM-hallucinated backronym with no primary-source support. Fixed the skill; added a short note inline. The articles under `articles/` explain the confusion and where it propagates from.

### Post-release review fixes (Codex audit)

- Replaced `result.overall_score` with the real attribute `result.score` in every skill (`dspy.EvaluationResult` does not have `.overall_score`).
- Skill docs and examples now return `dspy.Prediction(score, feedback)` everywhere — the earlier dict-returning examples would crash `dspy.Evaluate`'s parallel aggregator.
- Added `skills/dspy-rlm-module/example_rlm.py` (every skill now has a runnable `example_*.py`, matching the claim in `docs/usage.md`).
- Fixed `dspy.RLM` `max_output_chars` default: was documented as `10_000`, real default is `100_000`.
- Added `wandb_api_key` and `wandb_init_kwargs` to the GEPA constructor listing.
- Corrected `examples/README.md`'s reproduction instructions (removed references to non-existent `runs/latest/results.json` and `--bench --seeds 5` flag).
- New regression tests (`tests/test_skill_correctness.py`) now fail on: any `.overall_score` in skill docs, dict-returning metrics in skill examples, or a skill missing `example_*.py`.
