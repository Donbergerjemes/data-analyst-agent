import io
import math
from pathlib import Path
from typing import Annotated, Any, Literal

import pandas as pd
from pydantic import BaseModel, Field

from mistralai import agents

MAX_CSV_BYTES = 5 * 1024 * 1024
MAX_GROUP_RESULTS = 100

CsvPath = Annotated[
    str, Field(description="Path to the CSV file on the local machine, for example '/home/user/data.csv'.")
]


class Condition(BaseModel):
    """One row filter condition; multiple conditions are combined with AND."""

    column: str = Field(description="Exact name of the CSV column to filter on.")
    op: Literal["=", "!=", ">", ">=", "<", "<=", "in", "not in", "contains"] = Field(
        description="Comparison operator. 'in' and 'not in' expect a list value; "
        "'contains' is a case-insensitive substring match on text."
    )
    value: Any = Field(
        description="Value to compare with: a number, a string, or a list for 'in'/'not in'."
    )


class Aggregation(BaseModel):
    """One aggregation to compute for each group."""

    column: str = Field(description="Exact name of the CSV column to aggregate.")
    func: Literal["sum", "mean", "min", "max", "count", "std"] = Field(
        description="Aggregation function to apply to the column."
    )


def _read_csv(path: str) -> pd.DataFrame:
    file_path = Path(path).expanduser()
    if not file_path.is_file():
        raise agents.ToolError(f"CSV file not found: {path}. Check the path and try again.")
    if file_path.stat().st_size > MAX_CSV_BYTES:
        raise agents.ToolError(
            f"The CSV file is too large ({file_path.stat().st_size} bytes, limit {MAX_CSV_BYTES}). "
            "Ask for a smaller file or a subset of the data."
        )
    try:
        content = file_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise agents.ToolError(f"Could not read the CSV file: {exc}") from exc
    if not content.strip():
        raise agents.ToolError("The CSV file is empty. Check the file and try again.")
    try:
        df = pd.read_csv(io.StringIO(content))
    except Exception as exc:
        raise agents.ToolError(f"Could not parse the CSV file: {exc}") from exc
    if df.shape[1] == 0:
        raise agents.ToolError("The CSV file has no readable columns. Check its format.")
    return df


def _clean(value: Any) -> Any:
    if value is None:
        return None
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return value


def _records(df: pd.DataFrame, limit: int | None = None) -> list[dict]:
    data = df if limit is None else df.head(limit)
    return [
        {key: _clean(value) for key, value in row.items()}
        for row in data.to_dict(orient="records")
    ]


def _check_columns(df: pd.DataFrame, columns: list[str]) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise agents.ToolError(
            f"Unknown column(s): {missing}. Available columns: {list(df.columns)}."
        )


def _coerce_value(series: pd.Series, value: Any) -> Any:
    if pd.api.types.is_numeric_dtype(series) and isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            raise agents.ToolError(
                f"Value '{value}' is not numeric although column '{series.name}' is numeric."
            ) from None
    return value


@agents.tool(model_access="direct")
def load_csv(path: CsvPath) -> dict:
    """Load a local CSV file and return its structure: row count, column names and types,
    and a preview of the first rows. Call this first with the file path the user gives."""
    df = _read_csv(path)
    return {
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "dtypes": {str(c): str(t) for c, t in df.dtypes.items()},
        "preview": _records(df, limit=5),
    }


@agents.tool(model_access="direct")
def describe_columns(path: CsvPath) -> list[dict]:
    """Describe each column of a local CSV file: type, missing values, and basic statistics
    (min/max/mean for numeric columns, number of unique values and most common values
    for text columns)."""
    df = _read_csv(path)
    descriptions = []
    for column in df.columns:
        series = df[column]
        entry = {
            "column": str(column),
            "dtype": str(series.dtype),
            "missing": int(series.isna().sum()),
        }
        if pd.api.types.is_numeric_dtype(series):
            entry["min"] = _clean(series.min())
            entry["max"] = _clean(series.max())
            entry["mean"] = _clean(series.mean())
        else:
            entry["unique"] = int(series.nunique())
            entry["most_common"] = [
                {"value": _clean(value), "count": int(count)}
                for value, count in series.value_counts().head(3).items()
            ]
        descriptions.append(entry)
    return descriptions


@agents.tool(model_access="direct")
def filter_rows(
    path: CsvPath,
    conditions: Annotated[
        list[Condition],
        Field(description="Row conditions to combine with AND. Filter nothing if empty."),
    ],
    limit: Annotated[int, Field(description="Maximum number of matching rows to return.")] = 20,
) -> dict:
    """Filter rows of a local CSV file with AND-combined conditions and return the number of
    matching rows plus a preview of the first matching rows."""
    df = _read_csv(path)
    _check_columns(df, [c.column for c in conditions])
    mask = pd.Series(True, index=df.index)
    for condition in conditions:
        series = df[condition.column]
        if condition.op == "contains":
            mask &= series.astype(str).str.contains(
                str(condition.value), case=False, na=False, regex=False
            )
            continue
        if condition.op in ("in", "not in"):
            if not isinstance(condition.value, (list, tuple)):
                raise agents.ToolError(
                    f"Operator '{condition.op}' expects a list value for column '{condition.column}'."
                )
            values = [_coerce_value(series, v) for v in condition.value]
            mask &= series.isin(values) if condition.op == "in" else ~series.isin(values)
            continue
        value = _coerce_value(series, condition.value)
        if condition.op == "=":
            mask &= series == value
        elif condition.op == "!=":
            mask &= series != value
        elif condition.op == ">":
            mask &= series > value
        elif condition.op == ">=":
            mask &= series >= value
        elif condition.op == "<":
            mask &= series < value
        elif condition.op == "<=":
            mask &= series <= value
    filtered = df[mask]
    return {
        "total_rows": int(len(df)),
        "matched_rows": int(len(filtered)),
        "truncated": bool(len(filtered) > limit),
        "preview": _records(filtered, limit=limit),
    }


@agents.tool(model_access="direct")
def aggregate_by_group(
    path: CsvPath,
    group_by: Annotated[
        list[str], Field(description="Column(s) whose values define each group.")
    ],
    aggregations: Annotated[
        list[Aggregation],
        Field(description="Aggregations to compute for each group."),
    ],
) -> dict:
    """Compute aggregations (sum, mean, min, max, count, std) per group of one or more columns
    of a local CSV file. Returns the number of groups and one record per group with its row count."""
    df = _read_csv(path)
    _check_columns(df, group_by)
    _check_columns(df, [a.column for a in aggregations])
    if not aggregations:
        raise agents.ToolError("At least one aggregation is required.")
    named = {
        f"{a.column}_{a.func}": (a.column, a.func) for a in aggregations
    }
    named["group_rows"] = (group_by[0], "size")
    grouped = df.groupby(group_by, dropna=False).agg(**named).reset_index()
    grouped = grouped.sort_values(f"{aggregations[0].column}_{aggregations[0].func}", ascending=False)
    total = int(len(grouped))
    return {
        "total_groups": total,
        "truncated": bool(total > MAX_GROUP_RESULTS),
        "results": _records(grouped, limit=MAX_GROUP_RESULTS),
    }
