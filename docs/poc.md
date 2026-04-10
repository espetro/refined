You are prototyping a Python library called `refined-py` (working name).
It fills a gap in the Python ecosystem: a near-zero-runtime-overhead,
native-type-annotation-compatible refinement/phantom types library — inspired
by Scala's `fthomas/refined`, TypeScript's `typia`, and `ts-runtime-checks`.

## Goal
Produce a working prototype that demonstrates the core value proposition:
  1. Users annotate with standard `Annotated[T, predicate]` syntax
  2. In dev mode, violations are caught at the boundary (function call / dataclass init)
  3. In build/production mode, flat inlined `if/isinstance` checks are generated —
     zero library call overhead at runtime
  4. The type checker (mypy) understands the refined types as proper subtypes of T

## Architecture (follow this, do not redesign it)

### Layer 1 — Predicate vocabulary (`core.py`)
- Define combinator dataclasses: `Gt(n)`, `Lt(n)`, `Ge(n)`, `Le(n)`,
  `Interval(gt, lt)`, `Matches(regex)`, `MaxLen(n)`, `MinLen(n)`,
  `And(*preds)`, `Or(*preds)`, `Not(pred)`
- These are plain Python dataclasses, no logic yet
- Make them compatible with `annotated-types` primitives where they overlap
  (i.e., `Gt` should mirror `annotated_types.Gt`)
- Hard dependency: `annotated-types` only

### Layer 2 — Dev-mode enforcement (`enforce.py`)
- Use `beartype` as the runtime enforcement engine (optional dep)
- Write a `refine()` decorator that:
  a. Inspects `Annotated[T, predicate]` hints via `typing.get_type_hints(include_extras=True)`
  b. Translates each predicate into `beartype.vale.Is[lambda x: ...]`
  c. Wraps the function with `@beartype` dynamically
- Support `@refine_dataclass` that applies the same to a `@dataclass`'s `__init__`
- When `python -O` is used (`__debug__ == False`), the decorator must be a no-op
  — hard requirement, test this explicitly

### Layer 3 — Code generation CLI (`codegen.py`)
- Use `libcst` to write a codemod that:
  a. Finds all functions/methods with `Annotated[T, predicate]` parameters
  b. Injects flat `if not isinstance(x, T) or not <predicate_expr>: raise TypeError(...)`
     guards at the top of each function body
  c. Adds necessary imports (`re`, etc.) if not present
- Expose as `python -m refined_py.codegen <path>` CLI
- Output: modified source written back in-place (with a `--dry-run` flag that prints diff)
- The generated code must have ZERO import of `refined_py` at runtime

### Layer 4 — Mypy plugin (`mypy_plugin.py`)
- Implement a minimal mypy plugin that:
  a. Registers `Annotated[T, YourPredicate]` as a subtype of `T`
  b. Makes `Refined[int, Gt(0)]` usable as a type alias for `Annotated[int, Gt(0)]`
- Do NOT attempt predicate propagation inference in the prototype — that is v2 scope
- Reference `phantom-types` mypy plugin implementation as a structural template

## Iteration Order (strict — do not skip ahead)

- Use `uv` and `pyproject.toml` to manage the venv and dependencies
- Use a task runner to manage task dependencies
- Keep changes tracked via git, save changes in commits for every milestone. If something previously didn't work out, backtrack or branch out.
- Update `.gitignore` so you keep track ONLY of what's relevant; for example, skip .pyc files. If unsure, check on the internet common .gitignore patterns for python projects
- Set a 'validate' script or similar before milestone 1 that runs everything – formatter, linter, and any other validation step – and prints out a quick summary of what works and not, like:
  ```
  # if it works
  [x] formatter
  [x] linter

  # if it doesn't
  [x] formatter
  [–] linter
    > WARNING: ... # simply lists any warning or errors
  ```

### Milestone 1 — Smoke test (stop here first, confirm it works)
Build Layer 1 + Layer 2 only. Write a `examples/basic.py` that:
  - Defines `PositiveInt = Annotated[int, Gt(0)]`
  - Decorates a function `def double(x: PositiveInt) -> int` with `@refine`
  - Shows it raises on `double(-1)` and passes on `double(5)`
  - Shows it is a no-op when run with `python -O examples/basic.py`
Run it. Fix it. Do not proceed until this works end-to-end.

### Milestone 2 — Dataclass support
Extend Layer 2 to support `@refine_dataclass`. Write `examples/dataclass_example.py`.
Run it. Fix it.

### Milestone 3 — Codegen CLI
Build Layer 3. Write `examples/codegen_target.py` (unannotated-check version),
run `python -m refined_py.codegen examples/codegen_target.py --dry-run`,
confirm the diff is correct, then run without `--dry-run` and execute the output.
The output file must not import `refined_py`.

### Milestone 4 — Mypy plugin
Build Layer 4. Write `examples/mypy_check.py` and confirm
`mypy examples/mypy_check.py` reports no errors for valid usage and
an error for `x: Annotated[int, Gt(0)] = -1`.

## Repository structure to create
```
refined_py/
  __init__.py          # exports: Refined, refine, refine_dataclass + all predicates
  core.py              # Layer 1
  enforce.py           # Layer 2
  codegen.py           # Layer 3
  mypy_plugin.py       # Layer 4
  py.typed             # empty marker file for PEP 561
examples/
  basic.py
  dataclass_example.py
  codegen_target.py
tests/
  test_enforce.py
  test_codegen.py
pyproject.toml         # setuptools or hatchling, with optional dep groups
README.md              # minimal: install, 3 usage examples, architecture diagram
```

## pyproject.toml dependency groups
```toml
[project]
dependencies = ["annotated-types"]

[project.optional-dependencies]
runtime = ["beartype>=0.18"]
codegen = ["libcst>=1.1"]
dev     = ["beartype>=0.18", "libcst>=1.1", "mypy>=1.9", "pytest"]
```

## Decision rules for the agent loop
- If a milestone fails, fix only that milestone before proceeding
- If `beartype` API has changed, check beartype changelog before assuming a bug in your code
- If `libcst` CST transformation is ambiguous, prefer generating conservative verbose checks
  over clever one-liners — correctness over elegance in the prototype
- Do not add a dependency that isn't in the architecture above without flagging it as a
  deviation with a rationale comment in the code
- After completing all 4 milestones, run the full test suite and fix any failures
- Final deliverable: all milestones passing, `README.md` written, `pyproject.toml` complete
