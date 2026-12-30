import re
from math import ceil

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

# Column names that look like identifiers (order_id, id, id_number ...).
# Identifiers are labels, not measurements, so they are left out by default.
ID_PATTERN = re.compile(r"(^id$|_id$|^id_| id$)", re.IGNORECASE)

MIN_VALUES_FOR_IQR = 4

# ---- Isolation Forest settings ----
FOREST_SEED = 42            # fixed seed -> same results every run
MIN_ROWS_FOR_FOREST = 10    # fewer rows than this: the check is not meaningful
FOREST_MIN_SCORE = 0.55     # scores near 0.5 mean "nothing really stands out"


def numeric_candidate_columns(df: pd.DataFrame):
    """Split numerical columns into (usable_columns, excluded_id_like_columns)."""
    numeric_cols = list(df.select_dtypes(include="number").columns)
    excluded = [c for c in numeric_cols if ID_PATTERN.search(str(c))]
    usable = [c for c in numeric_cols if c not in excluded]
    return usable, excluded


# =====================================================================
# 1) IQR: extreme values in a single column
# =====================================================================
def iqr_analysis(df: pd.DataFrame, columns, k: float = 1.5):
    """Apply the IQR rule to each selected numerical column.

    IQR = Q3 - Q1
    Lower bound = Q1 - k * IQR
    Upper bound = Q3 + k * IQR

    Returns (bounds_table, outliers_table, skipped_columns).
    Missing values are ignored (never flagged).
    Columns with fewer than MIN_VALUES_FOR_IQR values are skipped.
    """
    bound_rows = []
    outlier_rows = []
    skipped = []

    for col in columns:
        series = df[col].dropna()
        if len(series) < MIN_VALUES_FOR_IQR:
            skipped.append(str(col))
            continue

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - k * iqr
        upper = q3 + k * iqr

        is_outlier = (series < lower) | (series > upper)

        for idx, value in series[is_outlier].items():
            outlier_rows.append(
                {
                    # +2 because row 1 of the file is the header row
                    "Row in file": int(idx) + 2,
                    "Column": str(col),
                    "Value": value,
                    "Lower bound": round(float(lower), 2),
                    "Upper bound": round(float(upper), 2),
                    "Direction": "below lower bound" if value < lower else "above upper bound",
                }
            )

        note = ""
        if iqr == 0:
            note = "IQR is 0 (middle 50% of values are identical), so any different value is flagged."

        bound_rows.append(
            {
                "Column": str(col),
                "Values used": int(len(series)),
                "Q1": round(float(q1), 2),
                "Q3": round(float(q3), 2),
                "IQR": round(float(iqr), 2),
                "Lower bound": round(float(lower), 2),
                "Upper bound": round(float(upper), 2),
                "Outliers found": int(is_outlier.sum()),
                "Note": note,
            }
        )

    bounds_table = pd.DataFrame(
        bound_rows,
        columns=["Column", "Values used", "Q1", "Q3", "IQR",
                 "Lower bound", "Upper bound", "Outliers found", "Note"],
    )
    outliers_table = pd.DataFrame(
        outlier_rows,
        columns=["Row in file", "Column", "Value", "Lower bound",
                 "Upper bound", "Direction"],
    )
    return bounds_table, outliers_table, skipped


def _fmt(x) -> str:
    """Format a number for display: 25000 -> '25,000', 53.875 -> '53.88'."""
    x = float(x)
    if x == int(x):
        return f"{int(x):,}"
    return f"{x:,.2f}"


def explain_outliers(df: pd.DataFrame, outliers: pd.DataFrame) -> dict:
    """Plain-English reasons for each row with extreme values, built from the
    real calculated limits and the column's median (no AI text generation).

    Returns {row_in_file: [sentence, sentence, ...]}."""
    reasons = {}
    if outliers.empty:
        return reasons

    col_lookup = {str(c): c for c in df.columns}

    for _, r in outliers.iterrows():
        col_name = r["Column"]
        typical = _fmt(df[col_lookup[col_name]].median())
        value = _fmt(r["Value"])
        if str(r["Direction"]).startswith("above"):
            text = (f"{col_name} is {value}, much higher than usual "
                    f"(usual upper limit: {_fmt(r['Upper bound'])}; "
                    f"typical value: {typical})")
        else:
            text = (f"{col_name} is {value}, much lower than usual "
                    f"(usual lower limit: {_fmt(r['Lower bound'])}; "
                    f"typical value: {typical})")
        reasons.setdefault(int(r["Row in file"]), []).append(text)

    return reasons


# =====================================================================
# 2) Isolation Forest: unusual combinations of values across columns
# =====================================================================
def isolation_forest_analysis(df: pd.DataFrame, columns, top_share: float = 0.05,
                              random_state: int = FOREST_SEED):
    """Score every row with Isolation Forest (scikit-learn).

    Preparation (original data is never changed):
      * infinite values are treated as missing
      * rows where every selected column is empty are not scored
      * columns with a single repeated value are dropped (nothing to learn)
      * remaining empty cells are filled with the column median, in a COPY

    The anomaly score is  -score_samples(...):  about 0.5 = average row,
    closer to 1 = easier to isolate = more unusual. It is a relative measure,
    not a probability and not proof of an error.

    A row is flagged if it is among the `top_share` most unusual rows
    (at least 1 row) AND its score is at least FOREST_MIN_SCORE.

    Returns (results_table, info_dict). results_table is empty if the check
    could not run; info_dict["message"] then says why.
    """
    columns = list(columns)
    info = {
        "ran": False,
        "message": "",
        "features": [],
        "dropped_constant": [],
        "rows_scored": 0,
        "imputed_cells": 0,
        "top_share": top_share,
    }
    empty = pd.DataFrame(columns=["Row in file", "Anomaly score", "Rank", "Flagged"])

    if not columns:
        info["message"] = "No numerical columns are selected."
        return empty, info

    data = df[columns].replace([np.inf, -np.inf], np.nan)
    data = data.loc[data.notna().any(axis=1)]

    features = [c for c in columns if data[c].nunique(dropna=True) > 1]
    info["dropped_constant"] = [str(c) for c in columns if c not in features]

    if len(features) < 2:
        info["message"] = (
            "The pattern check compares several columns, so it needs at least "
            "2 numerical columns whose values are not all the same."
        )
        return empty, info

    if len(data) < MIN_ROWS_FOR_FOREST:
        info["message"] = (
            f"The pattern check needs at least {MIN_ROWS_FOR_FOREST} rows with "
            f"numbers to work reliably (this file has {len(data)})."
        )
        return empty, info

    X = data[features]
    info["imputed_cells"] = int(X.isna().sum().sum())
    X = X.fillna(X.median())

    model = IsolationForest(n_estimators=100, random_state=random_state)
    model.fit(X)
    anomaly_score = -model.score_samples(X)

    n_rows = len(X)
    n_flag = max(1, ceil(top_share * n_rows))
    order = np.argsort(-anomaly_score, kind="stable")      # most unusual first
    rank = np.empty(n_rows, dtype=int)
    rank[order] = np.arange(1, n_rows + 1)

    flagged = (rank <= n_flag) & (anomaly_score >= FOREST_MIN_SCORE)

    results = pd.DataFrame(
        {
            "Row in file": X.index.to_numpy().astype(int) + 2,
            "Anomaly score": np.round(anomaly_score, 3),
            "Rank": rank,
            "Flagged": flagged,
        }
    )

    info.update(
        ran=True,
        features=[str(c) for c in features],
        rows_scored=n_rows,
    )
    return results, info


def explain_forest(df: pd.DataFrame, results: pd.DataFrame, info: dict,
                   iqr_reasons: dict) -> dict:
    """Evidence for every row flagged by Isolation Forest.

    Returns {row_in_file: {"score", "rank", "rows_scored",
                           "combination_only", "values_text"}}
    values_text lists the columns where the row differs most from the typical
    (median) value, so the user can see what the combination is made of.
    """
    explanations = {}
    if not info.get("ran") or results.empty:
        return explanations

    col_lookup = {str(c): c for c in df.columns}
    features = info["features"]

    spread = {}
    median = {}
    for name in features:
        series = df[col_lookup[name]].dropna()
        median[name] = series.median()
        iqr = series.quantile(0.75) - series.quantile(0.25)
        s = iqr if iqr > 0 else series.std()
        spread[name] = s if s and s > 0 else 1.0

    for _, r in results[results["Flagged"]].iterrows():
        row_in_file = int(r["Row in file"])
        record = df.iloc[row_in_file - 2]

        deviations = []
        for name in features:
            value = record[col_lookup[name]]
            if pd.isna(value):
                continue
            deviation = abs(value - median[name]) / spread[name]
            if deviation > 0:                      # skip values equal to the typical value
                deviations.append((deviation, name, value))
        deviations.sort(reverse=True)

        parts = [
            f"{name} = {_fmt(value)} (typical: {_fmt(median[name])})"
            for _, name, value in deviations[:3]
        ]

        explanations[row_in_file] = {
            "score": float(r["Anomaly score"]),
            "rank": int(r["Rank"]),
            "rows_scored": int(info["rows_scored"]),
            "combination_only": row_in_file not in iqr_reasons,
            "values_text": "; ".join(parts),
        }

    return explanations


# =====================================================================
# 3) Combine both methods
# =====================================================================
def combine_findings(iqr_reasons: dict, forest_explanations: dict) -> dict:
    """Group flagged rows by which method(s) flagged them."""
    iqr_rows = set(iqr_reasons)
    forest_rows = set(forest_explanations)
    return {
        "both": sorted(iqr_rows & forest_rows),
        "iqr_only": sorted(iqr_rows - forest_rows),
        "forest_only": sorted(forest_rows - iqr_rows),
        "all": sorted(iqr_rows | forest_rows),
    }


def build_review_table(df: pd.DataFrame, iqr_reasons: dict,
                       forest_explanations: dict) -> pd.DataFrame:
    """Full original rows flagged by either method, with the evidence in text
    columns. Used for the 'all flagged rows' table (and later, export)."""
    combined = combine_findings(iqr_reasons, forest_explanations)["all"]
    if not combined:
        return pd.DataFrame()

    found_by, why_values, why_pattern = [], [], []
    for row in combined:
        methods = []
        if row in iqr_reasons:
            methods.append("Extreme-value check (IQR)")
        if row in forest_explanations:
            methods.append("Pattern check (Isolation Forest)")
        found_by.append(" + ".join(methods))
        why_values.append("; ".join(iqr_reasons.get(row, [])))
        if row in forest_explanations:
            f = forest_explanations[row]
            why_pattern.append(
                f"Unusualness score {f['score']:.2f} (rank {f['rank']} of "
                f"{f['rows_scored']}). {f['values_text']}"
            )
        else:
            why_pattern.append("")

    review = df.iloc[[row - 2 for row in combined]].copy()
    review.insert(0, "Row in file", combined)
    review["Found by"] = found_by
    review["Extreme values"] = why_values
    review["Pattern check"] = why_pattern
    return review.reset_index(drop=True)