"""Computing new series from a user formula over existing series."""

from __future__ import annotations

import ast
import operator
import re
from collections.abc import Callable, Mapping
from typing import Any

import pandas as pd

from dataviz.logic.combine import ensure_datetime_index


def align_series(series: Mapping[str, pd.DataFrame], interval: str) -> pd.DataFrame:
    """Forward-fill resample each `Time`/`Value` frame and outer-join them on `Time`."""
    merged: pd.DataFrame | None = None
    for name, frame in series.items():
        indexed = ensure_datetime_index(frame[["Time", "Value"]]).rename(
            columns={"Value": name}
        )
        resampled = indexed.resample(interval).ffill()
        resampled = resampled[~resampled.index.duplicated(keep="first")].reset_index()
        merged = (
            resampled
            if merged is None
            else pd.merge(merged, resampled, on="Time", how="outer")
        )
    if merged is None:
        raise ValueError("Select at least one dataset.")
    return merged


_BINARY_OPS: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS: dict[type[ast.unaryop], Callable[[Any], Any]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_BACKTICKED = re.compile(r"`([^`]+)`")


def evaluate_formula(df: pd.DataFrame, formula: str) -> pd.Series:
    """Evaluate an arithmetic expression over the columns of `df`.

    The formula is parsed into an AST and only numbers, column names, parentheses and
    the operators `+ - * / // % **` are evaluated; anything else (calls, attributes,
    subscripts, ...) is rejected, so user input can never run arbitrary code.
    Column names that are not valid identifiers can be written between backticks.

    Raises:
        ValueError: for an empty, malformed or unsupported formula, or an unknown column.
    """
    formula = formula.strip()
    if not formula:
        raise ValueError("Formula is empty.")

    columns: dict[str, str] = {}

    def alias(match: re.Match[str]) -> str:
        name = f"__col{len(columns)}__"
        columns[name] = match.group(1)
        return name

    try:
        tree = ast.parse(_BACKTICKED.sub(alias, formula), mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid formula: {exc.msg}.") from exc

    def lookup(name: str) -> pd.Series:
        column = columns.get(name, name)
        if column not in df.columns:
            raise ValueError(f"Unknown column '{column}'.")
        return df[column]

    def evaluate(node: ast.expr):
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return node.value
        if isinstance(node, ast.Name):
            return lookup(node.id)
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
            return _BINARY_OPS[type(node.op)](evaluate(node.left), evaluate(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](evaluate(node.operand))
        raise ValueError("Only numbers, column names and + - * / // % ** are allowed.")

    result = evaluate(tree.body)
    if not isinstance(result, pd.Series):
        result = pd.Series(result, index=df.index)
    return result


def compute_new_series(
    series: Mapping[str, pd.DataFrame], interval: str, formula: str
) -> pd.DataFrame:
    """Return a `Time`/`Value` frame: `formula` applied to the aligned `series`."""
    aligned = align_series(series, interval)
    result = evaluate_formula(aligned, formula)
    return pd.DataFrame({"Time": aligned["Time"], "Value": result})
