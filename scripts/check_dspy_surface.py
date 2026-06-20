#!/usr/bin/env python
"""Validate the DSPy API surface this skill pack teaches.

The skills target the DSPy 3.3.x line (validated against the 3.3.0b1
pre-release) while remaining compatible with the 3.2.1 stable surface. This
script always validates the common surface and additionally validates the
3.3.x additions (ReActV2, the structured LM exception hierarchy, native
tool-call primitives, the typed LM boundary, RLM sandbox serialization) when
run against DSPy >= 3.3.

Because 3.3.0b1 is a pre-release, plain ``uv run --with dspy`` resolves the
3.2.1 stable wheel; pin the pre-release explicitly to exercise the 3.3 probes.
On environments whose system ``cryptography`` build is unusable, add
``--with cryptography`` so a working wheel is installed:

    env -u UV_EXCLUDE_NEWER uv run --prerelease=allow \
        --with 'dspy==3.3.0b1' --with cryptography \
        python scripts/check_dspy_surface.py
"""

from __future__ import annotations

import argparse
import inspect
import re
import sys
from collections.abc import Callable


def _params(obj: Callable) -> dict[str, inspect.Parameter]:
    return dict(inspect.signature(obj).parameters)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _assert_params(name: str, obj: Callable, required: set[str]) -> None:
    params = _params(obj)
    missing = sorted(required - set(params))
    _require(not missing, f"{name} missing params: {', '.join(missing)}")


def _version_tuple(version: str) -> tuple[int, int]:
    """Parse the leading ``major.minor`` from a version like ``3.3.0b1``."""
    match = re.match(r"(\d+)\.(\d+)", version or "")
    if not match:
        return (0, 0)
    return (int(match.group(1)), int(match.group(2)))


class _EchoModule:
    def __call__(self, question: str):
        import dspy

        return dspy.Prediction(answer=question)


def _check_common_surface(dspy) -> None:
    _assert_params(
        "dspy.GEPA",
        dspy.GEPA,
        {
            "metric",
            "auto",
            "max_full_evals",
            "max_metric_calls",
            "reflection_minibatch_size",
            "candidate_selection_strategy",
            "reflection_lm",
            "skip_perfect_score",
            "instruction_proposer",
            "component_selector",
            "use_merge",
            "max_merge_invocations",
            "track_stats",
            "track_best_outputs",
            "use_mlflow",
            "gepa_kwargs",
        },
    )
    _require(
        str(_params(dspy.GEPA)["candidate_selection_strategy"].default) == "pareto",
        "dspy.GEPA candidate_selection_strategy default changed",
    )

    # GEPA's detailed_results (DspyGEPAResult) exposes `candidates`, not the
    # `candidate_programs`/`reflection_traces` names some prose invents.
    from dspy.teleprompt.gepa.gepa import DspyGEPAResult

    gepa_result_fields = {f.name for f in __import__("dataclasses").fields(DspyGEPAResult)}
    _require(
        "candidates" in gepa_result_fields,
        "DspyGEPAResult should expose a `candidates` field",
    )
    _require(
        "candidate_programs" not in gepa_result_fields,
        "DspyGEPAResult has no `candidate_programs` field — do not teach it",
    )
    _require(
        "val_subscores" in gepa_result_fields and "val_aggregate_scores" in gepa_result_fields,
        "DspyGEPAResult should expose `val_subscores` and `val_aggregate_scores`",
    )

    better_together_params = _params(dspy.BetterTogether)
    _require("metric" in better_together_params, "BetterTogether missing metric")
    _require(
        any(p.kind is inspect.Parameter.VAR_KEYWORD for p in better_together_params.values()),
        "BetterTogether should accept arbitrary named optimizers via **kwargs",
    )
    _assert_params(
        "dspy.BetterTogether.compile",
        dspy.BetterTogether.compile,
        {"student", "trainset", "valset", "strategy", "optimizer_compile_args"},
    )

    _assert_params(
        "dspy.Evaluate",
        dspy.Evaluate,
        {"devset", "metric", "num_threads", "provide_traceback", "save_as_json"},
    )
    _assert_params(
        "dspy.LM",
        dspy.LM,
        {"model", "model_type", "temperature", "max_tokens", "cache", "use_developer_role"},
    )
    _assert_params(
        "dspy.SIMBA",
        dspy.SIMBA,
        {"metric", "bsize", "num_candidates", "max_steps", "max_demos"},
    )
    _assert_params(
        "dspy.Embedder.__call__",
        dspy.Embedder.__call__,
        {"inputs", "batch_size", "caching"},
    )
    _assert_params(
        "dspy.configure_cache",
        dspy.configure_cache,
        {"restrict_pickle", "safe_types"},
    )

    for name in ("Reasoning", "File", "Code"):
        _require(hasattr(dspy, name), f"dspy.{name} is missing")

    # RLM default stdout cap is 10_000 (not the older 100_000).
    _require(
        _params(dspy.RLM.__init__)["max_output_chars"].default == 10_000,
        "dspy.RLM max_output_chars default should be 10_000",
    )

    def gepa_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=1.0, feedback=f"ok for {pred_name or 'program'}")

    dspy.GEPA(
        metric=gepa_metric,
        auto="light",
        reflection_lm=dspy.LM("openai/gpt-5", temperature=1.0, max_tokens=32000),
    )

    def evaluate_metric(gold, pred, trace=None):
        return dspy.Prediction(score=float(pred.answer == gold.answer), feedback="ok")

    example = dspy.Example(question="ping", answer="ping").with_inputs("question")
    result = dspy.Evaluate(devset=[example], metric=evaluate_metric)(_EchoModule())
    _require(result.score == 100.0, "Evaluate did not aggregate Prediction metric score")
    _require(
        isinstance(result.results[0][2], dspy.Prediction),
        "Evaluate did not preserve Prediction metric result",
    )


def _check_dspy_33_surface(dspy) -> None:
    """Probes for surface added in the DSPy 3.3.x line."""
    # ReActV2 — experimental native-tool-calling ReAct; v1 still present.
    _require(hasattr(dspy, "ReActV2"), "dspy.ReActV2 is missing")
    _require(hasattr(dspy, "ReAct"), "dspy.ReAct (v1) should still exist")
    _assert_params("dspy.ReActV2", dspy.ReActV2.__init__, {"signature", "tools", "max_iters"})

    # Native tool-call primitives.
    for name in ("Tool", "ToolCall", "ToolCalls"):
        _require(hasattr(dspy, name), f"dspy.{name} is missing")

    # Typed, provider-neutral LM boundary.
    for name in ("LMRequest", "LMResponse", "BaseLM"):
        _require(hasattr(dspy, name), f"dspy.{name} is missing")

    # Structured LM exception hierarchy.
    for name in (
        "DSPyError",
        "LMError",
        "LMProviderError",
        "LMRateLimitError",
        "LMTimeoutError",
        "LMInvalidRequestError",
        "ContextWindowExceededError",
        "is_retryable_lm_error",
    ):
        _require(hasattr(dspy, name), f"dspy.{name} is missing")

    _require(
        issubclass(dspy.LMError, dspy.DSPyError),
        "dspy.LMError should subclass dspy.DSPyError",
    )
    _require(
        issubclass(dspy.ContextWindowExceededError, dspy.LMInvalidRequestError),
        "ContextWindowExceededError should re-parent under LMInvalidRequestError",
    )
    _require(
        callable(dspy.is_retryable_lm_error),
        "dspy.is_retryable_lm_error should be callable",
    )

    # Custom RLM sandbox objects.
    _require(hasattr(dspy, "SandboxSerializable"), "dspy.SandboxSerializable is missing")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--expected-version",
        default=None,
        help="If set, assert dspy.__version__ matches exactly (e.g. 3.3.0b1).",
    )
    args = parser.parse_args()

    import dspy

    version = getattr(dspy, "__version__", None)
    if args.expected_version is not None:
        _require(
            version == args.expected_version,
            f"Expected dspy {args.expected_version}, got {version!r}",
        )

    _check_common_surface(dspy)

    major_minor = _version_tuple(version or "")
    if major_minor >= (3, 3):
        _check_dspy_33_surface(dspy)
        scope = "common + 3.3.x"
    else:
        scope = "common (3.2.x; pin dspy>=3.3 to exercise 3.3.x probes)"

    print(f"OK: DSPy {version} surface matches dspy-agent-skills expectations [{scope}].")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
