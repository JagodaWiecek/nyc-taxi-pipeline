"""Compare the result of a generated SQL query with the result of the reference query."""

import math
from decimal import Decimal
from itertools import permutations

from src.config import LlmConfig

LLM = LlmConfig()


def _normalize(value):
    """Bring values to comparable Python types.
    Decimal is converted to float, and strings are stripped and lowercased.
    """
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _values_match(expected, actual, rel_tol: float, abs_tol: float) -> bool:
    """Compare two single values using the evaluation rules."""
    expected, actual = _normalize(expected), _normalize(actual)
    if expected is None or actual is None:
        return expected is actual
    if isinstance(expected, bool) or isinstance(actual, bool):
        return expected == actual
    if isinstance(expected, int) and isinstance(actual, int):
        return expected == actual
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return math.isclose(expected, actual, rel_tol=rel_tol, abs_tol=abs_tol)
    return expected == actual


def _row_matches(expected_row, actual_row, rel_tol: float, abs_tol: float) -> bool:
    """True if every value of the expected row matches the actual row."""
    return all(
        _values_match(e, a, rel_tol, abs_tol) for e, a in zip(expected_row, actual_row)
    )


def _rows_match(expected_rows, actual_rows, rel_tol: float, abs_tol: float) -> bool:
    """True if the rows can be paired one to one, ignoring row order.

    Uses bipartite matching (Kuhn's algorithm): an expected row may take an
    actual row already paired with another one if that one can move to a
    different matching row. This keeps the result correct when tolerances
    let one actual row match several expected rows.
    """
    candidates = [
        [
            j
            for j, actual_row in enumerate(actual_rows)
            if _row_matches(expected_row, actual_row, rel_tol, abs_tol)
        ]
        for expected_row in expected_rows
    ]
    paired_with = [None] * len(actual_rows)

    def assign(i: int, visited: set) -> bool:
        for j in candidates[i]:
            if j in visited:
                continue
            visited.add(j)
            if paired_with[j] is None or assign(paired_with[j], visited):
                paired_with[j] = i
                return True
        return False

    return all(assign(i, set()) for i in range(len(expected_rows)))


def results_match(
    expected: list[tuple],
    actual: list[tuple],
    rel_tol: float = LLM.rel_tol,
    abs_tol: float = LLM.abs_tol,
) -> bool:
    """True if the actual result answers the question like the expected result.

    Column names, row order and column order are ignored, and the actual
    result may contain extra columns.
    """
    if len(expected) != len(actual):
        return False
    if not expected:
        return True

    expected_width = len(expected[0])
    actual_width = len(actual[0])
    if actual_width < expected_width:
        return False

    for columns in permutations(range(actual_width), expected_width):
        projected = [tuple(row[i] for i in columns) for row in actual]
        if _rows_match(expected, projected, rel_tol, abs_tol):
            return True
    return False