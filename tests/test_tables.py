"""Unit tests for reading and writing tables."""
# pylint: disable=missing-class-docstring,missing-function-docstring

from datetime import date as Date
from decimal import Decimal
from importlib.resources import files
from pathlib import Path

import pytest

from redvis.errors import Error, Note
from redvis.tables import (
    Table,
    check_links,
    format_table,
    load_schema,
    parse_date,
    read_table,
)

ACCOUNTS = "number,name,statement\r\n"
ENTRIES = "series,number,date,description,document\r\n"
LINES = "series,number,account,amount,description\r\n"


def _read(tmp_path: Path, name: str, content: str) -> tuple[Table, list[str]]:
    """Read a table with the given content. Returns it and its error messages."""
    path = tmp_path / f"{name}.csv"
    path.write_bytes(content.encode())
    errors: list[Error] = []
    table = read_table(name, [path], errors)
    return table, [str(error).removeprefix(f"{path}:") for error in errors]


class TestLoadSchema:
    @pytest.mark.parametrize("package", ["redvis", "redvis.countries.sweden"])
    def test_every_schema_is_supported(self, package: str) -> None:
        names = [path.name for path in (files(package) / "schemas").iterdir()]
        assert names
        for name in names:
            assert load_schema(name.removesuffix(".json"), package).columns


class TestParseDate:
    def test_valid(self) -> None:
        assert parse_date("2026-01-28") == Date(2026, 1, 28)

    @pytest.mark.parametrize("text", ["20260128", "2026-W05-3", "2026-02-30", "", "x"])
    def test_invalid(self, text: str) -> None:
        with pytest.raises(ValueError, match="is not a date"):
            parse_date(text)


class TestReadTable:
    def test_values_have_their_types(self, tmp_path: Path) -> None:
        table, errors = _read(tmp_path, "entries", ENTRIES + "A,1,2026-01-28,Phone,\r\n")
        assert not errors
        assert table.rows[0].values == {
            "series": "A",
            "number": 1,
            "date": Date(2026, 1, 28),
            "description": "Phone",
            "document": None,
        }

    def test_get_value_of_wrong_type(self, tmp_path: Path) -> None:
        table, _ = _read(tmp_path, "entries", ENTRIES + "A,1,2026-01-28,Phone,\r\n")
        with pytest.raises(TypeError, match="document is None, not str"):
            table.rows[0].get("document", str)

    @pytest.mark.parametrize("text", ["100", "100.5", "-100.50", "0.00"])
    def test_amount(self, tmp_path: Path, text: str) -> None:
        table, errors = _read(tmp_path, "lines", f"{LINES}A,1,1930,{text},\r\n")
        assert not errors
        assert table.rows[0].get("amount", Decimal) == Decimal(text)

    @pytest.mark.parametrize("text", ["1.234", "1e3", "NaN", "INF", "1 000", "+1", "x"])
    def test_bad_amount(self, tmp_path: Path, text: str) -> None:
        _, errors = _read(tmp_path, "lines", f"{LINES}A,1,1930,{text},\r\n")
        assert errors == [
            f"2: error: amount: {text!r} is not a number with at most two decimals"
        ]

    @pytest.mark.parametrize(
        ("row", "message"),
        [
            (",1,2026-01-28,Phone,", "series: missing"),
            ("A,x,2026-01-28,Phone,", "number: 'x' is not a whole number"),
            ("A,0,2026-01-28,Phone,", "number: 0 is less than 1"),
            ("A,1,28/1,Phone,", "date: '28/1' is not a date (YYYY-MM-DD)"),
            ("A,1,2026-01-28,Phone", "expected 5 columns, found 4"),
            ("", "expected 5 columns, found 0"),
        ],
    )
    def test_bad_row(self, tmp_path: Path, row: str, message: str) -> None:
        table, errors = _read(tmp_path, "entries", f"{ENTRIES}{row}\r\n")
        assert errors == [f"2: error: {message}"]
        assert not table.rows

    def test_value_outside_enum(self, tmp_path: Path) -> None:
        _, errors = _read(tmp_path, "accounts", f"{ACCOUNTS}1930,Bank,x\r\n")
        assert errors == ["2: error: statement: 'x' is not one of: balance, income"]

    def test_reports_every_error(self, tmp_path: Path) -> None:
        _, errors = _read(tmp_path, "entries", f"{ENTRIES},x,,,\r\nA,1,x,Phone,\r\n")
        assert [error.split(":")[0] for error in errors] == ["2", "2", "2", "2", "3"]

    @pytest.mark.parametrize("header", ["", "number,name\r\n", "name,number,statement\r\n"])
    def test_bad_header(self, tmp_path: Path, header: str) -> None:
        _, errors = _read(tmp_path, "accounts", header)
        assert errors == ["1: error: expected the header number,name,statement"]

    def test_line_number_after_value_that_spans_lines(self, tmp_path: Path) -> None:
        content = f'{ACCOUNTS}1930,"Bank\r\naccount",balance\r\n1940,,balance\r\n'
        _, errors = _read(tmp_path, "accounts", content)
        assert errors == ["4: error: name: missing"]

    def test_unclosed_quote(self, tmp_path: Path) -> None:
        _, errors = _read(tmp_path, "accounts", f'{ACCOUNTS}1930,"Bank,balance\r\n')
        assert errors == ["2: error: unexpected end of data"]

    def test_lf_and_byte_order_mark(self, tmp_path: Path) -> None:
        content = "\ufeffnumber,name,statement\n1930,Företagskonto,balance"
        table, errors = _read(tmp_path, "accounts", content)
        assert not errors
        assert table.rows[0].get("name", str) == "Företagskonto"

    def test_duplicate_key(self, tmp_path: Path) -> None:
        rows = "1930,Bank,balance\r\n1930,Cash,balance\r\n"
        _, errors = _read(tmp_path, "accounts", ACCOUNTS + rows)
        path = tmp_path / "accounts.csv"
        assert errors == [
            f"3: error: number 1930 is already used\n{path}:2: note: first used here"
        ]

    def test_several_files(self, tmp_path: Path) -> None:
        paths = [tmp_path / "a.csv", tmp_path / "b.csv"]
        for path in paths:
            path.write_text(f"{ENTRIES}A,1,2026-01-28,Phone,\r\n", encoding="utf-8")
        errors: list[Error] = []
        table = read_table("entries", paths, errors)
        assert [row.path for row in table.rows] == paths
        note = Note(paths[0], 2, "first used here")
        message = "series A, number 1 is already used"
        assert errors == [Error(paths[1], 2, message, note)]

    def test_same_file_twice(self, tmp_path: Path) -> None:
        path = tmp_path / "lines.csv"
        path.write_text(f"{LINES}A,1,1930,1.00,\r\n", encoding="utf-8")
        errors: list[Error] = []
        table = read_table("lines", [path, path], errors)
        assert len(table.rows) == 1
        assert errors == [Error(path, None, "file given more than once")]

    def test_missing_file(self, tmp_path: Path) -> None:
        errors: list[Error] = []
        read_table("lines", [tmp_path / "x.csv"], errors)
        assert errors == [Error(tmp_path / "x.csv", None, "No such file or directory")]

    def test_not_utf8(self, tmp_path: Path) -> None:
        path = tmp_path / "accounts.csv"
        path.write_bytes(f"{ACCOUNTS}1930,Företagskonto,balance\r\n".encode("latin-1"))
        errors: list[Error] = []
        read_table("accounts", [path], errors)
        assert errors == [Error(path, None, "not a UTF-8 file")]


class TestCheckLinks:
    def test_rows_must_exist(self, tmp_path: Path) -> None:
        accounts, _ = _read(tmp_path, "accounts", f"{ACCOUNTS}1930,Bank,balance\r\n")
        entries, _ = _read(tmp_path, "entries", f"{ENTRIES}A,1,2026-01-28,Phone,\r\n")
        lines, _ = _read(
            tmp_path, "lines", f"{LINES}A,1,1930,1.00,\r\nA,2,1931,1.00,\r\n"
        )
        path = tmp_path / "lines.csv"
        assert check_links([accounts, entries, lines]) == [
            Error(path, 3, "series A, number 2 not found in entries"),
            Error(path, 3, "account 1931 not found in accounts"),
        ]


    def test_two_tables_with_the_same_name(self, tmp_path: Path) -> None:
        accounts, _ = _read(tmp_path, "accounts", f"{ACCOUNTS}1930,Bank,balance\r\n")
        bad, _ = _read(tmp_path, "balance_sheet", "account,amount\r\n1931,1.00\r\n")
        good, _ = _read(tmp_path, "balance_sheet", "account,amount\r\n1930,1.00\r\n")
        message = "account 1931 not found in accounts"
        assert check_links([accounts, bad, good]) == [
            Error(tmp_path / "balance_sheet.csv", 2, message)
        ]


class TestFormatTable:
    def test_header_and_rows(self) -> None:
        text = format_table("income_statement", [("3001", "-500.00")])
        assert text == "account,amount\r\n3001,-500.00\r\n"
