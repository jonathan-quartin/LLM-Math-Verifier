"""
Algebra step verifier — minimal prototype using SymPy.

Supported operations: add, subtract, multiply, divide, factor,
                      expand, complete_the_square, substitute, solve
"""

import sympy as sp

# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def parse_equation(expr_str: str):
    """
    Parse "x**2 - 4*x = 0" into (lhs, rhs) as SymPy expressions.
    If there is no "=", rhs defaults to 0.
    """
    expr_str = expr_str.strip()
    if "=" in expr_str:
        left, right = expr_str.split("=", 1)
    else:
        left, right = expr_str, "0"

    x = sp.Symbol("x")
    lhs = sp.sympify(left.strip(), locals={"x": x})
    rhs = sp.sympify(right.strip(), locals={"x": x})
    return lhs, rhs


def equations_equivalent(lhs1, rhs1, lhs2, rhs2) -> bool:
    """
    Two equations A=B and C=D are equivalent when A-B == C-D (or A-B == -(C-D)).
    Both orientations are checked to handle rearrangements like "0 = x**2 - 4*x".
    """
    diff1 = sp.expand(lhs1 - rhs1)
    diff2 = sp.expand(lhs2 - rhs2)
    return sp.simplify(diff1 - diff2) == 0 or sp.simplify(diff1 + diff2) == 0


def _parse_solution_set(solution_str: str) -> list:
    """
    Parse a claimed answer like "x = 0 or x = 4" into a list of SymPy values [0, 4].
    Also handles bare values like "0 or 4".
    """
    x = sp.Symbol("x")
    roots = []
    for part in solution_str.split("or"):
        part = part.strip()
        if "=" in part:
            _, val = part.split("=", 1)
            roots.append(sp.sympify(val.strip(), locals={"x": x}))
        else:
            roots.append(sp.sympify(part, locals={"x": x}))
    return roots


# ---------------------------------------------------------------------------
# Operation verifiers
# ---------------------------------------------------------------------------

def _verify_add_subtract(step: dict, sign: int) -> dict:
    """sign=+1 for add, sign=-1 for subtract."""
    try:
        lhs1, rhs1 = parse_equation(step["from"])
        lhs2, rhs2 = parse_equation(step["to"])
        x = sp.Symbol("x")
        val = sp.sympify(step["value"], locals={"x": x})

        expected_lhs = sp.expand(lhs1 + sign * val)
        expected_rhs = sp.expand(rhs1 + sign * val)

        if equations_equivalent(expected_lhs, expected_rhs, lhs2, rhs2):
            return {"valid": True, "error": None}
        return {"valid": False, "error": "invalid_transformation"}
    except Exception as e:
        return {"valid": False, "error": f"parse_error: {e}"}


def _verify_multiply_divide(step: dict, is_divide: bool) -> dict:
    """
    Checks multiply/divide. Flags division by a variable — the solution set
    may shrink (e.g. dividing x^2 = 4x by x drops the root x=0).
    """
    try:
        lhs1, rhs1 = parse_equation(step["from"])
        lhs2, rhs2 = parse_equation(step["to"])
        x = sp.Symbol("x")
        val = sp.sympify(step["value"], locals={"x": x})

        if is_divide and val.free_symbols:
            return {
                "valid": False,
                "error": "division_by_variable: dividing by a variable may lose solutions",
            }

        if is_divide:
            expected_lhs = sp.simplify(lhs1 / val)
            expected_rhs = sp.simplify(rhs1 / val)
        else:
            expected_lhs = sp.expand(lhs1 * val)
            expected_rhs = sp.expand(rhs1 * val)

        if equations_equivalent(expected_lhs, expected_rhs, lhs2, rhs2):
            return {"valid": True, "error": None}
        return {"valid": False, "error": "invalid_transformation"}
    except Exception as e:
        return {"valid": False, "error": f"parse_error: {e}"}


def _verify_factor(step: dict) -> dict:
    """
    Checks the factored form in 'to' is algebraically equal to 'from'.
    We don't re-derive the factoring — equivalence is sufficient.
    """
    try:
        lhs1, rhs1 = parse_equation(step["from"])
        lhs2, rhs2 = parse_equation(step["to"])
        if equations_equivalent(lhs1, rhs1, lhs2, rhs2):
            return {"valid": True, "error": None}
        return {"valid": False, "error": "invalid_transformation"}
    except Exception as e:
        return {"valid": False, "error": f"parse_error: {e}"}


def _verify_expand(step: dict) -> dict:
    """
    Checks that expanding 'from' (via sp.expand) gives 'to'.
    Useful for distributing products like (x+2)(x-3) -> x^2 - x - 6.
    """
    try:
        lhs1, rhs1 = parse_equation(step["from"])
        lhs2, rhs2 = parse_equation(step["to"])
        expanded_lhs = sp.expand(lhs1)
        expanded_rhs = sp.expand(rhs1)
        if equations_equivalent(expanded_lhs, expanded_rhs, lhs2, rhs2):
            return {"valid": True, "error": None}
        return {"valid": False, "error": "invalid_transformation"}
    except Exception as e:
        return {"valid": False, "error": f"parse_error: {e}"}


def _verify_complete_the_square(step: dict) -> dict:
    """
    Checks that the completed-square form in 'to' is algebraically equal to 'from'.
    Like 'factor', we verify equivalence rather than re-deriving the transformation.
    """
    try:
        lhs1, rhs1 = parse_equation(step["from"])
        lhs2, rhs2 = parse_equation(step["to"])
        if equations_equivalent(lhs1, rhs1, lhs2, rhs2):
            return {"valid": True, "error": None}
        return {"valid": False, "error": "invalid_transformation"}
    except Exception as e:
        return {"valid": False, "error": f"parse_error: {e}"}


def _verify_substitute(step: dict) -> dict:
    """
    Substitutes step["variable"] = step["value"] into 'from' and checks it gives 'to'.
    Defaults to substituting x if "variable" is not specified.

    Example:
        {"from": "x**2 - 4*x", "to": "0", "operation": "substitute",
         "variable": "x", "value": "0"}
    """
    try:
        lhs1, rhs1 = parse_equation(step["from"])
        lhs2, rhs2 = parse_equation(step["to"])
        x = sp.Symbol("x")

        var = sp.Symbol(step.get("variable", "x"))
        val = sp.sympify(step["value"], locals={"x": x})

        sub_lhs = sp.expand(lhs1.subs(var, val))
        sub_rhs = sp.expand(rhs1.subs(var, val))

        if equations_equivalent(sub_lhs, sub_rhs, lhs2, rhs2):
            return {"valid": True, "error": None}
        return {"valid": False, "error": "invalid_transformation"}
    except Exception as e:
        return {"valid": False, "error": f"parse_error: {e}"}


def _verify_solve(step: dict) -> dict:
    """
    Verifies the final answer step.

    Two checks are performed:
    1. Every claimed root actually satisfies the 'from' equation.
    2. The claimed root set matches sp.solve — no roots missing or invented.

    'to' should look like "x = 0 or x = 4".
    """
    try:
        lhs, rhs = parse_equation(step["from"])
        x = sp.Symbol("x")
        expr = lhs - rhs  # equation is expr = 0

        claimed_roots = _parse_solution_set(step["to"])

        # Check 1: each claimed root satisfies the equation
        for root in claimed_roots:
            residual = sp.simplify(expr.subs(x, root))
            if residual != 0:
                return {
                    "valid": False,
                    "error": f"invalid_transformation: x={root} does not satisfy the equation",
                }

        # Check 2: no roots are missing or invented
        actual_roots = sp.solve(expr, x)
        claimed_set = {sp.simplify(r) for r in claimed_roots}
        actual_set = {sp.simplify(r) for r in actual_roots}

        if claimed_set != actual_set:
            missing = actual_set - claimed_set
            extra = claimed_set - actual_set
            parts = []
            if missing:
                parts.append(f"missing roots: {missing}")
            if extra:
                parts.append(f"extra roots: {extra}")
            return {"valid": False, "error": f"invalid_transformation: {', '.join(parts)}"}

        return {"valid": True, "error": None}
    except Exception as e:
        return {"valid": False, "error": f"parse_error: {e}"}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

OPERATION_MAP = {
    "add":                 lambda s: _verify_add_subtract(s, +1),
    "subtract":            lambda s: _verify_add_subtract(s, -1),
    "multiply":            lambda s: _verify_multiply_divide(s, is_divide=False),
    "divide":              lambda s: _verify_multiply_divide(s, is_divide=True),
    "factor":              _verify_factor,
    "expand":              _verify_expand,
    "complete_the_square": _verify_complete_the_square,
    "substitute":          _verify_substitute,
    "solve":               _verify_solve,
}


def verify_step(step: dict) -> dict:
    """
    Verify a single algebraic step.

    Required keys: "from", "to", "operation"
    Optional keys: "value" (add/subtract/multiply/divide/substitute),
                   "variable" (substitute)

    Returns {"valid": bool, "error": str | None}
    """
    op = step.get("operation", "").lower()
    if op not in OPERATION_MAP:
        return {"valid": False, "error": f"unknown_operation: '{op}'"}
    return OPERATION_MAP[op](step)


def verify_solution(steps: list[dict]) -> list[dict]:
    """
    Verify a sequence of steps in order.

    Also checks consistency: the 'to' of step N must match the 'from' of step N+1.

    Returns a list of result dicts, one per step:
        {"step": <original dict>, "valid": bool, "error": str | None}
    """
    results = []
    for i, step in enumerate(steps):
        # Consistency check between consecutive steps
        if i > 0:
            prev_to = steps[i - 1]["to"].strip()
            curr_from = step["from"].strip()
            if prev_to != curr_from:
                try:
                    lhs_prev, rhs_prev = parse_equation(prev_to)
                    lhs_curr, rhs_curr = parse_equation(curr_from)
                    if not equations_equivalent(lhs_prev, rhs_prev, lhs_curr, rhs_curr):
                        results.append({
                            "step": step,
                            "valid": False,
                            "error": "mismatch_between_steps",
                        })
                        continue
                except Exception as e:
                    results.append({
                        "step": step,
                        "valid": False,
                        "error": f"mismatch_between_steps: parse_error {e}",
                    })
                    continue

        result = verify_step(step)
        results.append({"step": step, **result})

    return results


def measure_accuracy(solutions: list[list[dict]]) -> dict:
    """
    Measure accuracy across a collection of solutions.

    Each element of `solutions` is a list of steps (i.e. what you'd pass
    to verify_solution).  Useful for evaluating LLM-generated answers in bulk.

    Returns:
    {
        "total_solutions":        int,
        "fully_valid_solutions":  int,   # every step correct
        "total_steps":            int,
        "valid_steps":            int,
        "step_accuracy":          float, # valid_steps / total_steps
        "solution_accuracy":      float, # fully_valid_solutions / total_solutions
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
    """
    per_solution = []
    total_steps = 0
    total_valid = 0
    fully_valid_count = 0

    for steps in solutions:
        results = verify_solution(steps)
        n_valid = sum(1 for r in results if r["valid"])
        n_total = len(results)
        all_valid = n_valid == n_total

        total_steps += n_total
        total_valid += n_valid
        if all_valid:
            fully_valid_count += 1

        per_solution.append({
            "valid":        all_valid,
            "valid_steps":  n_valid,
            "total_steps":  n_total,
            "step_results": results,
        })

    n = len(solutions)
    return {
        "total_solutions":       n,
        "fully_valid_solutions": fully_valid_count,
        "total_steps":           total_steps,
        "valid_steps":           total_valid,
        "step_accuracy":         total_valid / total_steps if total_steps else 0.0,
        "solution_accuracy":     fully_valid_count / n if n else 0.0,
        "per_solution":          per_solution,
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def print_results(label: str, results: list[dict]):
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")
    for i, r in enumerate(results):
        status = "VALID  " if r["valid"] else "INVALID"
        op  = r["step"].get("operation", "?")
        frm = r["step"]["from"]
        to  = r["step"]["to"]
        err = f"  -> {r['error']}" if r["error"] else ""
        print(f"  Step {i+1} [{status}]  {op}: '{frm}'  =>  '{to}'{err}")


def print_accuracy(label: str, report: dict):
    print(f"\n{'='*60}")
    print(f"  Accuracy report: {label}")
    print(f"{'='*60}")
    print(f"  Solutions:  {report['fully_valid_solutions']}/{report['total_solutions']} fully valid"
          f"  ({report['solution_accuracy']:.0%})")
    print(f"  Steps:      {report['valid_steps']}/{report['total_steps']} valid"
          f"  ({report['step_accuracy']:.0%})")
    for i, s in enumerate(report["per_solution"]):
        tag = "OK" if s["valid"] else "FAIL"
        print(f"    Solution {i+1} [{tag}]: {s['valid_steps']}/{s['total_steps']} steps valid")


def run_tests():
    # ------------------------------------------------------------------
    # 1. Correct solution: x^2 = 4x  ->  x=0 or x=4
    # ------------------------------------------------------------------
    correct = [
        {"from": "x**2 = 4*x",       "to": "x**2 - 4*x = 0", "operation": "subtract", "value": "4*x"},
        {"from": "x**2 - 4*x = 0",   "to": "x*(x - 4) = 0",  "operation": "factor"},
        {"from": "x*(x - 4) = 0",    "to": "x = 0 or x = 4", "operation": "solve"},
    ]
    print_results("Correct solution: x^2 = 4x", verify_solution(correct))

    # ------------------------------------------------------------------
    # 2. Wrong final answer — claims only x=4 (missing x=0)
    # ------------------------------------------------------------------
    missing_root = [
        {"from": "x**2 = 4*x",     "to": "x**2 - 4*x = 0", "operation": "subtract", "value": "4*x"},
        {"from": "x**2 - 4*x = 0", "to": "x*(x - 4) = 0",  "operation": "factor"},
        {"from": "x*(x - 4) = 0",  "to": "x = 4",           "operation": "solve"},
    ]
    print_results("Missing root (x=0 not claimed)", verify_solution(missing_root))

    # ------------------------------------------------------------------
    # 3. Division by variable — loses a root
    # ------------------------------------------------------------------
    divide_by_x = [
        {"from": "x**2 = 4*x", "to": "x = 4", "operation": "divide", "value": "x"},
    ]
    print_results("Divide both sides by x", verify_solution(divide_by_x))

    # ------------------------------------------------------------------
    # 4. Expand operation: (x+2)*(x-3) = 0  ->  x^2 - x - 6 = 0
    # ------------------------------------------------------------------
    expand_steps = [
        {"from": "(x+2)*(x-3) = 0", "to": "x**2 - x - 6 = 0", "operation": "expand"},
    ]
    print_results("Expand: (x+2)(x-3) = 0", verify_solution(expand_steps))

    # ------------------------------------------------------------------
    # 5. Complete the square: x^2 + 6x = 7  ->  (x+3)^2 = 16
    # ------------------------------------------------------------------
    ctq_steps = [
        {"from": "x**2 + 6*x = 7", "to": "(x+3)**2 = 16", "operation": "complete_the_square"},
        {"from": "(x+3)**2 = 16",  "to": "x = 1 or x = -7", "operation": "solve"},
    ]
    print_results("Complete the square: x^2 + 6x = 7", verify_solution(ctq_steps))

    # ------------------------------------------------------------------
    # 6. Substitute x=0 into x^2 - 4x and check it gives 0
    # ------------------------------------------------------------------
    sub_steps = [
        {"from": "x**2 - 4*x", "to": "0", "operation": "substitute",
         "variable": "x", "value": "0"},
    ]
    print_results("Substitute x=0 into x^2 - 4x", verify_solution(sub_steps))

    # ------------------------------------------------------------------
    # 7. Mismatch between steps
    # ------------------------------------------------------------------
    mismatch = [
        {"from": "x**2 = 4*x",     "to": "x**2 - 4*x = 0", "operation": "subtract", "value": "4*x"},
        {"from": "x**2 - 5*x = 0", "to": "x*(x - 5) = 0",  "operation": "factor"},  # wrong 'from'
    ]
    print_results("Mismatch between steps", verify_solution(mismatch))

    # ------------------------------------------------------------------
    # 8. measure_accuracy across multiple solution attempts
    # ------------------------------------------------------------------
    solution_a = correct          # all valid
    solution_b = missing_root     # last step invalid
    solution_c = divide_by_x     # step 1 invalid

    report = measure_accuracy([solution_a, solution_b, solution_c])
    print_accuracy("3 solution attempts", report)


if __name__ == "__main__":
    run_tests()