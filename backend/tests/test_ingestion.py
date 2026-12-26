import pytest

from ingestion import MAX_FILE_BYTES, MAX_ROWS, UploadValidationError, preprocess_csv


HEADER = "receipt_id,sale_date,product_name,category,quantity,unit_price\n"


def parse(rows: str):
    return preprocess_csv((HEADER + rows).encode(), "sales.csv")


def test_valid_rows_duplicate_and_invalid_feedback():
    result = parse(
        "R1,2026-01-01, Laptop , Electronics ,2,45000\n"
        "R1,2026-01-01,Laptop,Electronics,2,45000.00\n"
        "R2,2026-01-02,Rice,Grocery,0,120\n"
        "R3,2026-01-03,Rice,Grocery,4,120\n"
    )
    assert (result["total_rows"], result["valid_rows"], result["duplicates_removed"], result["invalid_rows"]) == (4, 2, 1, 1)
    assert result["records"][0]["product_name"] == "Laptop"
    assert result["issues"][0]["row"] == 4


def test_conflicting_receipt_id_rejects_whole_upload():
    with pytest.raises(UploadValidationError, match="Conflicting values"):
        parse("R1,2026-01-01,Laptop,Electronics,2,45000\nR1,2026-01-01,Laptop,Electronics,3,45000\n")


@pytest.mark.parametrize("rows", [
    "R1,2026-01-01,Rice,Grocery,,100\n",
    "R1,2026-01-01,Rice,Grocery,1,-1\n",
    "R1,bad-date,Rice,Grocery,1,100\n",
    "R1,2026-01-01,Rice,Grocery,1,1.999\n",
])
def test_invalid_only_file_is_rejected(rows):
    with pytest.raises(UploadValidationError, match="no valid"):
        parse(rows)


def test_missing_column_is_rejected():
    with pytest.raises(UploadValidationError, match="Missing required columns"):
        preprocess_csv(b"receipt_id,sale_date\nR1,2026-01-01\n", "sales.csv")


def test_non_csv_file_is_rejected():
    with pytest.raises(UploadValidationError, match=".csv"):
        preprocess_csv(b"data", "sales.txt")


def test_file_size_limit_is_enforced_before_parsing():
    with pytest.raises(UploadValidationError, match="5 MB"):
        preprocess_csv(b"x" * (MAX_FILE_BYTES + 1), "sales.csv")


def test_row_count_limit_is_enforced():
    rows = "R1,2026-01-01,Rice,Grocery,1,100\n" * (MAX_ROWS + 1)
    with pytest.raises(UploadValidationError, match="20,000"):
        parse(rows)
