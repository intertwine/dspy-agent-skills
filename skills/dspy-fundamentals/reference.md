# DSPy Fundamentals — API Reference

Extended detail for `dspy-fundamentals`. Source: https://dspy.ai/api/ and https://dspy.ai/tutorials/cache/ (DSPy 3.3.x; validated against the 3.3.0b1 pre-release, June 2026).

## `dspy.configure`

```python
dspy.configure(
    lm: dspy.BaseLM | None = None,
    track_usage: bool = False,
    async_max_workers: int = 8,
    adapter: dspy.Adapter | None = None,  # ChatAdapter / JSONAdapter / XMLAdapter
    callbacks: list[dspy.callbacks.BaseCallback] | None = None,
    warn_on_type_mismatch: bool = True,
)
```

Sets thread-local defaults. Use `dspy.context(...)` as a `with`-block to scope overrides.

## `dspy.LM`

```python
dspy.LM(
    model: str,                    # "provider/model-name"
    model_type: Literal["chat", "text", "responses"] = "chat",
    api_key: str | None = None,
    api_base: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    cache: bool = True,
    callbacks: list[BaseCallback] | None = None,
    num_retries: int = 3,
    provider: dspy.Provider | None = None,
    finetuning_model: str | None = None,
    launch_kwargs: dict | None = None,
    train_kwargs: dict | None = None,
    use_developer_role: bool = False,
    **kwargs,                      # forwarded to the provider backend
)
```

`.copy(rollout_id=n)` creates a deterministic variant that bypasses cache collisions.

## `dspy.Signature`

Two forms:

**String shorthand**: `dspy.Predict("question -> answer")`, `dspy.Predict("context, question -> answer: str")`.

**Class form** (preferred for production):

```python
class Sig(dspy.Signature):
    """Instruction string (docstring becomes the LM instruction)."""
    in_field: str = dspy.InputField(desc="optional field description")
    out_field: MyPydanticType = dspy.OutputField(desc="...")
```

Fields support any serializable type including Pydantic models, `list[T]`, `dict[K, V]`, `Literal[...]`.

In DSPy 3.3.x, `prefix=`, `format=`, and `parser=` on `InputField` / `OutputField` are deprecated no-ops. Use `desc=` plus real Python types instead.

## Predictor constructors

| Class | Signature |
|---|---|
| `dspy.Predict` | `Predict(signature, callbacks=None, **config)` |
| `dspy.ChainOfThought` | `ChainOfThought(signature, rationale_field=None, rationale_field_type=str, **config)` |
| `dspy.ReAct` | `ReAct(signature: type[Signature], tools: list[Callable], max_iters: int = 20)` |
| `dspy.ReActV2` | `ReActV2(signature: type[Signature], tools: list[Callable \| Tool], max_iters: int = 20)` — experimental; native tool calling |
| `dspy.ProgramOfThought` | `ProgramOfThought(signature, max_iters: int = 3, interpreter: PythonInterpreter \| None = None)` |
| `dspy.RLM` | `RLM(signature, max_iterations=20, max_llm_calls=50, max_output_chars=10_000, verbose=False, tools=None, sub_lm=None, interpreter=None)` |

## `dspy.Module`

Base class. Override `forward(self, **kwargs) -> dspy.Prediction`. Key methods:

- `.named_predictors()` → iterator of `(name, Predict)` — used by optimizers.
- `.dump_state()` / `.load_state(state)` — in-memory.
- `.save(path, save_program=False)` / `.load(path)` — JSON state.
- `.save(dir, save_program=True)` then `dspy.load(dir)` — full program via cloudpickle.
- `.inspect_history(n=1)` — print last N LM calls.
- `.get_lm()` — the module's LM (falls back to `dspy.settings.lm`).
- `.batch(examples, num_threads=8)` — parallel execution.

## Custom LM backends (3.3.x)

If `dspy.LM("provider/model")` is not enough, subclass `dspy.BaseLM`.

```python
class MyLM(dspy.BaseLM):
    @property
    def supports_function_calling(self) -> bool:
        return False

    @property
    def supports_reasoning(self) -> bool:
        return False

    @property
    def supports_response_schema(self) -> bool:
        return False

    @property
    def supported_params(self) -> set[str]:
        return set()

    def forward(self, prompt=None, messages=None, **kwargs):
        ...
```

DSPy's adapters read those capability properties directly from `BaseLM`, which keeps
custom backends decoupled from LiteLLM internals. DSPy 3.3 adds a **typed,
provider-neutral LM boundary**: set `forward_contract = "typed_lm"` and return a
`dspy.LMResponse` (from a `dspy.LMRequest`) to opt into the typed path; the default
`"legacy"` contract keeps returning OpenAI-shaped dicts. `BaseLM.dump_state()` now
strips API keys, and `BaseLM.load_state(state, allow_custom_lm_class=...)` gates
loading non-`dspy.LM` classes for safety.

### LM error handling (3.3.x)

DSPy 3.3 wraps provider/LiteLLM failures into a `dspy.DSPyError` → `dspy.LMError`
hierarchy, so callers catch DSPy types rather than provider-specific ones:

```
DSPyError
└── LMError
    ├── LMTransportError
    ├── LMConfigurationError → LMNotConfiguredError
    ├── LMUnsupportedFeatureError
    ├── LMProviderError
    │   ├── LMAuthError / LMBillingError / LMRateLimitError
    │   ├── LMInvalidRequestError → {ContextWindowExceededError, LMUnsupportedModelError}
    │   ├── LMTimeoutError / LMServerError
    └── LMUnexpectedError
```

- `dspy.ContextWindowExceededError` is retained (now under `LMInvalidRequestError`),
  so a custom backend can still `raise dspy.ContextWindowExceededError(model=self.model, message=...)`.
- Use `dspy.is_retryable_lm_error(e)` (true for rate-limit / timeout / 5xx /
  transport errors) for retry decisions instead of matching provider status codes.
- Catch `dspy.LMError` to handle any LM failure; catch a subclass for targeted handling.

## Cache and production safety

DSPy uses in-memory and on-disk caches by default. For agent workflows that may reuse caches across projects or machines, prefer a project-local cache directory:

```bash
export DSPY_CACHEDIR=.cache/dspy
```

When reading untrusted or long-lived disk caches, enable restricted pickle deserialization:

```python
dspy.configure_cache(restrict_pickle=True)
```

If you cache custom dataclasses or Pydantic objects, register every trusted type with `safe_types=[...]`. Otherwise DSPy treats unknown cached objects as cache misses instead of deserializing them.

Provider-side prompt caching is also available for supported providers via `cache_control_injection_points` on `dspy.LM(...)`. Use it for repeated long system prompts, especially `dspy.ReAct` or long instruction modules.

## Adapters

Controls how signatures serialize to/from the LM:

- `dspy.ChatAdapter` (default) — JSON-in-markdown with section headers.
- `dspy.JSONAdapter` — strict JSON I/O; best for tool-calling models.
- `dspy.XMLAdapter` — XML-tagged fields; good for Claude models with complex structures.

Set via `dspy.configure(adapter=dspy.JSONAdapter())`.

## Common pitfalls (from https://dspy.ai/faqs/)

1. **Context-too-long after optimization** — too many bootstrapped demos. Reduce `max_bootstrapped_demos` or passage count.
2. **Cache churn on serverless** — set `DSPY_CACHEDIR` env var.
3. **Freeze compiled modules** — after multi-stage optimization, set `module._compiled = True` to prevent further tuning.
4. **Vertex AI prefix** — use `vertex_ai/` (not `gemini/`), and `vertex_project` + `vertex_location` kwargs.
5. **`track_usage=True` costs memory** — disable in high-QPS production if not needed.
