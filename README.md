# LLM Math Verifier

A SymPy-based algebraic step verifier for evaluating how accurately LLMs solve single-variable algebra problems. Feed a standardized quiz prompt to any LLM, then run its JSON output through this script to get an objective accuracy score — per step and per solution.

---

## How It Works

The verifier checks each algebraic step in a solution by:

1. **Parsing** the `from` and `to` expressions using SymPy.
2. **Applying** the claimed operation symbolically (e.g. subtract `4*x` from both sides).
3. **Comparing** the expected result to the claimed result — using symbolic equivalence, not string matching.
4. **Flagging** logical errors such as dividing by a variable (which silently drops roots), missing roots, invented roots, or mismatches between consecutive steps.

---

## Supported Operations

| Operation             | What It Checks |
|-----------------------|----------------|
| `add`                 | Both sides increased by `value` |
| `subtract`            | Both sides decreased by `value` |
| `multiply`            | Both sides multiplied by `value` |
| `divide`              | Both sides divided by `value`; rejects division by a variable |
| `factor`              | Factored form is algebraically equivalent to the original |
| `expand`              | Expanded form matches `sp.expand()` of the original |
| `complete_the_square` | Completed-square form is algebraically equivalent |
| `substitute`          | Substituting `variable = value` into `from` gives `to` |
| `solve`               | Every claimed root satisfies the equation; no roots are missing or invented |

---

## Installation

Requires Python 3.10+ and SymPy.

```bash
pip install sympy
```

No other dependencies. Clone or download `verify.py` and import it directly.

---

## Step Format

Each algebraic step is a Python dictionary with these keys:

| Key         | Required | Description |
|-------------|----------|-------------|
| `from`      | Yes      | The equation or expression before the step (e.g. `"x**2 = 4*x"`) |
| `to`        | Yes      | The equation or expression after the step (e.g. `"x**2 - 4*x = 0"`) |
| `operation` | Yes      | One of the supported operations listed above |
| `value`     | Sometimes | The operand for `add`, `subtract`, `multiply`, `divide`, `substitute` |
| `variable`  | No       | Variable name for `substitute` (defaults to `"x"`) |

Expressions use standard Python/SymPy syntax: `**` for exponentiation, `*` for multiplication.

---

## API Reference

### `verify_step(step: dict) -> dict`

Verifies a single algebraic step.

```python
from verify import verify_step

result = verify_step({
    "from": "x**2 = 4*x",
    "to":   "x**2 - 4*x = 0",
    "operation": "subtract",
    "value": "4*x"
})
# {"valid": True, "error": None}
```

Returns `{"valid": bool, "error": str | None}`.

---

### `verify_solution(steps: list[dict]) -> list[dict]`

Verifies a full sequence of steps in order. Also checks that the `to` of each step matches the `from` of the next.

```python
from verify import verify_solution

steps = [
    {"from": "x**2 = 4*x",       "to": "x**2 - 4*x = 0", "operation": "subtract", "value": "4*x"},
    {"from": "x**2 - 4*x = 0",   "to": "x*(x - 4) = 0",  "operation": "factor"},
    {"from": "x*(x - 4) = 0",    "to": "x = 0 or x = 4", "operation": "solve"},
]

results = verify_solution(steps)
for r in results:
    print(r["valid"], r["error"])
```

Returns a list of `{"step": dict, "valid": bool, "error": str | None}`.

---

### `measure_accuracy(solutions: list[list[dict]]) -> dict`

Measures accuracy across multiple LLM-generated solutions at once — ideal for batch evaluation.

```python
from verify import measure_accuracy

report = measure_accuracy([solution_1_steps, solution_2_steps, ...])
print(report["solution_accuracy"])  # fraction of fully-correct solutions
print(report["step_accuracy"])      # fraction of individually-correct steps
```

Returns:

```python
{
    "total_solutions":       int,
    "fully_valid_solutions": int,    # solutions where every step is correct
    "total_steps":           int,
    "valid_steps":           int,
    "step_accuracy":         float,  # valid_steps / total_steps
    "solution_accuracy":     float,  # fully_valid_solutions / total_solutions
    "per_solution": [
        {
            "valid":        bool,
            "valid_steps":  int,
            "total_steps":  int,
            "step_results": [...]    # raw verify_solution output
        },
        ...
    ]
}
```

---

## End-to-End LLM Evaluation Workflow

1. **Feed** the prompt in `quiz_prompt.txt` to an LLM of your choice.
2. **Copy** the LLM's JSON output (a list of 10 solution step arrays).
3. **Paste** it into a Python script and pass it to `measure_accuracy()`:

```python
import json
from verify import measure_accuracy, print_accuracy

# Paste the LLM's output here
llm_output = json.loads("""
[
  [
    {"from": "x**2 - 5*x + 6 = 0", "to": "(x-2)*(x-3) = 0", "operation": "factor"},
    {"from": "(x-2)*(x-3) = 0",    "to": "x = 2 or x = 3",  "operation": "solve"}
  ],
  ...
]
""")

report = measure_accuracy(llm_output)
print_accuracy("My LLM", report)
```

4. **Interpret** the output:

```
============================================================
  Accuracy report: My LLM
============================================================
  Solutions:  8/10 fully valid  (80%)
  Steps:      23/25 valid  (92%)
    Solution 1 [OK]: 2/2 steps valid
    Solution 2 [OK]: 3/3 steps valid
    Solution 3 [FAIL]: 2/3 steps valid
    ...
```

---

## Running the Built-in Tests

The script includes a self-test suite that exercises all supported operations:

```bash
python verify.py
```

Expected output covers: correct solutions, missing roots, division by a variable, expand, complete the square, substitution, step mismatches, and a multi-solution accuracy report.

---

## Error Types

| Error string | Meaning |
|---|---|
| `invalid_transformation` | The claimed step does not follow algebraically from the previous one |
| `division_by_variable` | Dividing by an expression containing `x` — may silently drop roots |
| `mismatch_between_steps` | The `from` of step N doesn't match the `to` of step N−1 |
| `parse_error: ...` | SymPy could not parse the expression string |
| `unknown_operation: '...'` | The operation name is not recognised |

---

## Notes and Limitations

- Only single-variable problems using `x` are supported.
- Complex/imaginary roots are handled by SymPy but may produce unexpected output depending on the problem.
- The `factor` and `complete_the_square` operations verify algebraic equivalence, not the canonical form — a factoring that is technically correct but unusual will still pass.
- The verifier does not infer what operation was performed — the LLM must label each step explicitly.
