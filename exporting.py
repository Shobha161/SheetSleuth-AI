import io

import pandas as pd
from openpyxl.utils import get_column_letter

from detection import build_review_table, combine_findings

RESULT_COLUMNS = [
    "SheetSleuth: flagged",
    "SheetSleuth: found by",
    "SheetSleuth: extreme value reason",
    "SheetSleuth: pattern reason",
    "SheetSleuth: unusualness score",
]


def _safe_text(text: str) -> str:
    """Stop spreadsheet programs from treating our generated text as a formula."""
    if text and text[0] in "=+-@":
        return "'" + text
    return text


def flagged_rows_table(df, iqr_reasons, forest_explanations) -> pd.DataFrame:
    """Flagged rows (full original values) with the evidence in text columns."""
    table = build_review_table(df, iqr_reasons, forest_explanations)
    for col in ("Extreme values", "Pattern check"):
        if col in table.columns:
            table[col] = table[col].map(_safe_text)
    return table


def annotated_dataset(df, iqr_reasons, forest_explanations, forest_results) -> pd.DataFrame:
    """The original spreadsheet, unchanged, plus result columns added at the end.

    Original values are never altered. Rows are in the original order."""
    out = df.copy()
    findings = combine_findings(iqr_reasons, forest_explanations)
    flagged = set(findings["all"])

    row_numbers = [i + 2 for i in range(len(df))]   # row 1 of the file is the header

    scores = {}
    if forest_results is not None and not forest_results.empty:
        scores = dict(zip(forest_results["Row in file"], forest_results["Anomaly score"]))

    found_by, extreme_reason, pattern_reason = [], [], []
    for row in row_numbers:
        methods = []
        if row in iqr_reasons:
            methods.append("Extreme-value check (IQR)")
        if row in forest_explanations:
            methods.append("Pattern check (Isolation Forest)")
        found_by.append(" + ".join(methods))
        extreme_reason.append(_safe_text("; ".join(iqr_reasons.get(row, []))))
        if row in forest_explanations:
            f = forest_explanations[row]
            pattern_reason.append(_safe_text(
                f"Unusualness score {f['score']:.2f} (rank {f['rank']} of "
                f"{f['rows_scored']}). {f['values_text']}"
            ))
        else:
            pattern_reason.append("")

    out["SheetSleuth: flagged"] = ["Yes" if r in flagged else "No" for r in row_numbers]
    out["SheetSleuth: found by"] = found_by
    out["SheetSleuth: extreme value reason"] = extreme_reason
    out["SheetSleuth: pattern reason"] = pattern_reason
    out["SheetSleuth: unusualness score"] = [scores.get(r) for r in row_numbers]
    return out


def to_csv_bytes(table: pd.DataFrame) -> bytes:
    # utf-8-sig adds a marker so Excel shows non-English characters correctly
    return table.to_csv(index=False).encode("utf-8-sig")


def to_excel_bytes(sheets: dict) -> bytes:
    """Write {sheet_name: DataFrame} to an .xlsx file held in memory."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            sheet_name = name[:31]
            frame.to_excel(writer, sheet_name=sheet_name, index=False)
            worksheet = writer.sheets[sheet_name]
            for position, col in enumerate(frame.columns, start=1):
                longest = max(
                    [len(str(col))] + [len(str(v)) for v in frame[col].head(200)]
                )
                worksheet.column_dimensions[get_column_letter(position)].width = min(longest + 2, 80)
            worksheet.freeze_panes = "A2"
    return buffer.getvalue()