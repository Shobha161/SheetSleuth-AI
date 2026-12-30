import pandas as pd


def overview_stats(df: pd.DataFrame) -> dict:
    """Overall counts for the whole spreadsheet."""
    total_cells = df.shape[0] * df.shape[1]
    missing_total = int(df.isna().sum().sum())
    missing_pct = round(100 * missing_total / total_cells, 2) if total_cells else 0.0
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "missing_total": missing_total,
        "missing_pct": missing_pct,
        "duplicate_rows": int(df.duplicated().sum()),
    }


def column_profile(df: pd.DataFrame) -> pd.DataFrame:
    """One row per column: data type, missing values, unique values."""
    n_rows = len(df)
    missing = df.isna().sum()
    return pd.DataFrame(
        {
            "Column": [str(c) for c in df.columns],
            "Data type": [str(t) for t in df.dtypes],
            "Missing": missing.values,
            "Missing %": (missing.values / n_rows * 100).round(2),
            "Unique values": df.nunique(dropna=True).values,
        }
    )


def numeric_summary(df: pd.DataFrame):
    """Mean, median, min, max and standard deviation for numerical columns.
    Returns None if the spreadsheet has no numerical columns."""
    numeric = df.select_dtypes(include="number")
    if numeric.shape[1] == 0:
        return None
    summary = pd.DataFrame(
        {
            "Mean": numeric.mean(),
            "Median": numeric.median(),
            "Min": numeric.min(),
            "Max": numeric.max(),
            "Std dev": numeric.std(),
        }
    ).round(2)
    summary.index.name = "Column"
    return summary.reset_index()