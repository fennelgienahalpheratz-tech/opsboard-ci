import pytest

GOOD_CSV = (
    "region,product,amount,sale_date\n"
    "EMEA,Widget,100.50,2026-10-01\n"
    "EMEA,Gadget,50.00,2026-10-02\n"
    "APAC,Widget,75.25,2026-10-03\n"
)


def upload(client, headers, content=GOOD_CSV, filename="sales.csv"):
    files = {"file": (filename, content.encode("utf-8"), "text/csv")}
    return client.post("/sales/upload", files=files, headers=headers)


def test_upload_inserts_every_valid_row(client, headers):
    r = upload(client, headers)
    assert r.status_code == 201
    assert r.json() == {"inserted": 3, "skipped": 0}


@pytest.mark.parametrize("filename", ["sales.txt", "sales.xlsx", "sales.csv.exe", "sales"])
def test_upload_rejects_non_csv_files(client, headers, filename):
    r = upload(client, headers, filename=filename)
    assert r.status_code == 400


@pytest.mark.parametrize(
    "bad_row",
    [
        "EMEA,Widget,not-a-number,2026-10-01",  # bad amount
        "EMEA,Widget,10.00,01/10/2026",  # wrong date format
        "EMEA,Widget,10.00,2026-13-45",  # impossible date
        "EMEA,Widget,,2026-10-01",  # empty amount
    ],
)
def test_upload_skips_malformed_rows(client, headers, bad_row):
    r = upload(client, headers, content=GOOD_CSV + bad_row + "\n")
    assert r.json() == {"inserted": 3, "skipped": 1}


def test_upload_with_missing_column_skips_every_row(client, headers):
    content = "region,product,sale_date\nEMEA,Widget,2026-10-01\n"
    assert upload(client, headers, content=content).json() == {"inserted": 0, "skipped": 1}


def test_upload_header_only_inserts_nothing(client, headers):
    r = upload(client, headers, content="region,product,amount,sale_date\n")
    assert r.json() == {"inserted": 0, "skipped": 0}


def test_upload_trims_whitespace(client, headers):
    upload(client, headers, content="region,product,amount,sale_date\n  EMEA , Widget ,10,2026-10-01\n")
    record = client.get("/sales/records", headers=headers).json()[0]
    assert record["region"] == "EMEA"
    assert record["product"] == "Widget"


def test_summary_is_empty_before_any_upload(client, headers):
    assert client.get("/sales/summary", headers=headers).json() == []


def test_summary_groups_totals_by_region(client, headers):
    upload(client, headers)
    summary = {row["region"]: row for row in client.get("/sales/summary", headers=headers).json()}
    assert summary["EMEA"]["total_amount"] == pytest.approx(150.50)
    assert summary["EMEA"]["record_count"] == 2
    assert summary["APAC"]["total_amount"] == pytest.approx(75.25)
    assert summary["APAC"]["record_count"] == 1


def test_summary_adds_up_across_uploads(client, headers):
    upload(client, headers)
    upload(client, headers)
    summary = {row["region"]: row for row in client.get("/sales/summary", headers=headers).json()}
    assert summary["EMEA"]["record_count"] == 4
    assert summary["EMEA"]["total_amount"] == pytest.approx(301.00)


def test_records_lists_uploaded_rows(client, headers):
    upload(client, headers)
    records = client.get("/sales/records", headers=headers).json()
    assert len(records) == 3
    assert {r["product"] for r in records} == {"Widget", "Gadget"}


def test_records_returns_dates_in_iso_format(client, headers):
    upload(client, headers)
    record = client.get("/sales/records", headers=headers).json()[0]
    assert record["sale_date"] == "2026-10-01"


@pytest.mark.parametrize("skip,limit,expected", [(0, 2, 2), (2, 2, 1), (3, 10, 0), (0, 100, 3)])
def test_records_pagination(client, headers, skip, limit, expected):
    upload(client, headers)
    r = client.get(f"/sales/records?skip={skip}&limit={limit}", headers=headers)
    assert len(r.json()) == expected


def test_large_upload(client, headers):
    rows = "".join(f"EMEA,Item{i},1.00,2026-10-01\n" for i in range(500))
    r = upload(client, headers, content="region,product,amount,sale_date\n" + rows)
    assert r.json() == {"inserted": 500, "skipped": 0}
