"""CSV validation and normalization for dataset uploads."""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal, InvalidOperation

import pandas as pd
from pandas.errors import EmptyDataError, ParserError

COLUMNS = ("receipt_id", "sale_date", "product_name", "category", "quantity", "unit_price")
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 20_000


class UploadValidationError(ValueError):
    def __init__(self, message: str, issues: list[dict] | None = None):
        super().__init__(message)
        self.issues = issues or []


def preprocess_csv(content: bytes, filename: str) -> dict:
    if not filename.lower().endswith(".csv"):
        raise UploadValidationError("Choose a .csv file.")
    if not content:
        raise UploadValidationError("The CSV file is empty.")
    if len(content) > MAX_FILE_BYTES:
        raise UploadValidationError("CSV files must be 5 MB or smaller.")
    if b"\x00" in content:
        raise UploadValidationError("The file is not a valid text CSV.")

    try:
        frame = pd.read_csv(io.BytesIO(content), dtype=str, keep_default_na=False, encoding="utf-8-sig", on_bad_lines="error")
    except (UnicodeDecodeError, EmptyDataError, ParserError, ValueError) as exc:
        raise UploadValidationError("Unable to parse CSV. Use UTF-8 text with a header row and consistent columns.") from exc

    frame.columns = [str(column).strip() for column in frame.columns]
    if len(set(frame.columns)) != len(frame.columns):
        raise UploadValidationError("CSV column names must be unique.")
    missing = [column for column in COLUMNS if column not in frame.columns]
    if missing:
        raise UploadValidationError("Missing required columns: " + ", ".join(missing))
    if len(frame) > MAX_ROWS:
        raise UploadValidationError(f"CSV files may contain at most {MAX_ROWS:,} data rows.")
    if frame.empty:
        raise UploadValidationError("The CSV has no data rows.")

    frame = frame.loc[:, list(COLUMNS)].fillna("")
    for column in COLUMNS:
        frame[column] = frame[column].astype(str).str.strip()

    parsed_dates = pd.to_datetime(frame["sale_date"], format="%Y-%m-%d", errors="coerce")
    numeric_quantities = pd.to_numeric(frame["quantity"], errors="coerce")
    numeric_prices = pd.to_numeric(frame["unit_price"], errors="coerce")

    records: list[dict] = []
    issues: list[dict] = []
    seen: dict[str, tuple] = {}
    duplicates_removed = 0

    for position, (_, row) in enumerate(frame.iterrows(), start=2):
        errors: list[str] = []
        receipt_id, sale_date, product_name, category, quantity, unit_price = (row[column] for column in COLUMNS)
        if not receipt_id: errors.append("receipt_id is required")
        elif len(receipt_id) > 100: errors.append("receipt_id is too long")
        if not product_name: errors.append("product_name is required")
        elif len(product_name) > 200: errors.append("product_name is too long")
        if not category: errors.append("category is required")
        elif len(category) > 100: errors.append("category is too long")
        parsed_date = parsed_dates.iloc[position - 2]
        if not sale_date or pd.isna(parsed_date): errors.append("sale_date must be YYYY-MM-DD")
        parsed_quantity = numeric_quantities.iloc[position - 2]
        try:
            quantity_value = Decimal(quantity)
            if pd.isna(parsed_quantity) or not quantity_value.is_finite() or quantity_value != quantity_value.to_integral_value() or quantity_value <= 0 or quantity_value > 2_147_483_647:
                errors.append("quantity must be a positive whole number")
        except InvalidOperation:
            errors.append("quantity must be a positive whole number")
            quantity_value = Decimal(0)
        parsed_price = numeric_prices.iloc[position - 2]
        try:
            price_value = Decimal(unit_price)
            if pd.isna(parsed_price) or not price_value.is_finite() or price_value < 0 or price_value > Decimal("9999999999.99") or price_value.as_tuple().exponent < -2:
                errors.append("unit_price must be a non-negative amount with at most 2 decimal places")
        except InvalidOperation:
            errors.append("unit_price must be a non-negative amount with at most 2 decimal places")
            price_value = Decimal(0)

        if errors:
            issues.append({"row": position, "receipt_id": receipt_id[:100], "reason": "; ".join(errors)})
            continue

        normalized_date: date = parsed_date.date()
        key = (normalized_date, product_name, category, int(quantity_value), price_value)
        if receipt_id in seen:
            if seen[receipt_id] == key:
                duplicates_removed += 1
                continue
            raise UploadValidationError(
                f"Conflicting values for receipt_id '{receipt_id}' at CSV row {position}. Resolve the conflict and upload again.",
                [{"row": position, "receipt_id": receipt_id, "reason": "Conflicting values for an existing receipt ID"}],
            )
        seen[receipt_id] = key
        records.append({
            "receipt_id": receipt_id, "sale_date": normalized_date,
            "product_name": product_name, "category": category,
            "quantity": int(quantity_value), "unit_price": price_value,
        })

    if not records:
        raise UploadValidationError("The CSV contains no valid sales records.", issues[:20])
    return {
        "records": records, "total_rows": len(frame), "valid_rows": len(records),
        "duplicates_removed": duplicates_removed, "invalid_rows": len(issues),
        "issues": issues[:20],
    }
