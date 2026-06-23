"""Data quality assessment."""

from typing import Any

import pandas as pd


def assess_quality(df: pd.DataFrame) -> tuple[float, list[dict[str, Any]], list[str]]:
    """Run quality checks and return score, issues, recommendations."""
    issues: list[dict[str, Any]] = []
    recommendations: list[str] = []
    penalty = 0.0

    # Missing values
    for col in df.columns:
        null_count = int(df[col].isnull().sum())
        if null_count > 0:
            ratio = null_count / len(df)
            severity = "critical" if ratio > 0.5 else "warning" if ratio > 0.1 else "info"
            issues.append(
                {
                    "type": "missing_values",
                    "column": str(col),
                    "severity": severity,
                    "message": f"{null_count} missing values ({ratio:.1%})",
                    "count": null_count,
                }
            )
            penalty += ratio * 20
            if ratio > 0.1:
                recommendations.append(f"Consider imputing or removing column '{col}' with {ratio:.1%} missing values")

    # Duplicate rows
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        issues.append(
            {
                "type": "duplicate_rows",
                "column": None,
                "severity": "warning",
                "message": f"{dup_count} duplicate rows found",
                "count": dup_count,
            }
        )
        penalty += min(dup_count / max(len(df), 1) * 30, 15)
        recommendations.append("Remove duplicate rows before training")

    # Constant columns
    for col in df.columns:
        if df[col].nunique(dropna=True) <= 1:
            issues.append(
                {
                    "type": "constant_column",
                    "column": str(col),
                    "severity": "warning",
                    "message": "Column has only one unique value",
                    "count": 1,
                }
            )
            penalty += 5
            recommendations.append(f"Drop constant column '{col}'")

    # High cardinality categoricals
    for col in df.select_dtypes(include=["object"]).columns:
        unique_ratio = df[col].nunique(dropna=True) / max(len(df), 1)
        if unique_ratio > 0.9:
            issues.append(
                {
                    "type": "high_cardinality",
                    "column": str(col),
                    "severity": "info",
                    "message": f"High cardinality ({unique_ratio:.1%} unique)",
                    "count": int(df[col].nunique()),
                }
            )

    # Outliers for numeric (IQR method)
    for col in df.select_dtypes(include="number").columns:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        outliers = ((series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)).sum()
        if outliers > 0:
            issues.append(
                {
                    "type": "outliers",
                    "column": str(col),
                    "severity": "info",
                    "message": f"{int(outliers)} potential outliers (IQR)",
                    "count": int(outliers),
                }
            )

    overall_score = max(0.0, min(100.0, 100.0 - penalty))
    if not recommendations:
        recommendations.append("Data quality looks good for training")
    return round(overall_score, 2), issues, recommendations
