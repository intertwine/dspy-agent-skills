"""DSPy 3.3.x ReActV2 (native tool calling) demo — runnable as a smoke test.

`dspy.ReActV2` is the DSPy 3.3 experimental ReAct rebuilt around the LM's
native tool-calling path. It accepts plain Python callables (or `dspy.Tool`
objects), supports parallel tool calls, and preserves provider tool-call IDs.
`dspy.ReAct` (v1) still exists and is not deprecated.

Usage:
    uv run python example_reactv2.py --dry-run     # construct without an LM
    OPENAI_API_KEY=... uv run python example_reactv2.py

The --dry-run path exercises ReActV2 + tool construction without calling an LM.
"""

from __future__ import annotations

import argparse
import os


def add(a: int, b: int) -> int:
    """Return the sum of two integers."""
    return a + b


def multiply(a: int, b: int) -> int:
    """Return the product of two integers."""
    return a * b


def build_program():
    import dspy

    class MathQA(dspy.Signature):
        """Answer the arithmetic question using the provided tools."""

        question: str = dspy.InputField()
        answer: str = dspy.OutputField(desc="the final numeric answer")

    # ReActV2 takes the same (signature, tools, max_iters) shape as ReAct v1,
    # but tools may be plain callables or dspy.Tool objects and are dispatched
    # through native tool calling.
    return dspy.ReActV2(MathQA, tools=[add, multiply], max_iters=6)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Skip LM call")
    parser.add_argument("--model", default=os.getenv("DSPY_MODEL", "openai/gpt-4o"))
    parser.add_argument("--question", default="What is (17 + 5) * 3?")
    args = parser.parse_args()

    import dspy

    program = build_program()

    if args.dry_run:
        print(f"OK: constructed {type(program).__name__} with predictors:")
        for name, _ in program.named_predictors():
            print(f"  - {name}")
        return 0

    # ReActV2 needs an LM that supports native tool calling.
    dspy.configure(lm=dspy.LM(args.model), track_usage=True)
    pred = program(question=args.question)
    print("Answer:", pred.answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
