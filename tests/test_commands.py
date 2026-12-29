"""Tests that run whole commands and look at what they leave behind."""
# pylint: disable=missing-class-docstring,missing-function-docstring

import subprocess
import sys
from pathlib import Path

import pytest
from helpers import BOOKS_ARGS, replace

from redvis.cli import main

INCOME_STATEMENT = ["accounting", "income-statement", *BOOKS_ARGS]
BALANCE_SHEET = ["accounting", "balance-sheet", *BOOKS_ARGS, "--opening", "opening.csv"]
OUTPUTS = [
    (INCOME_STATEMENT, b"account,amount\r\n3001,-500.00\r\n5010,120.30\r\n"),
    (BALANCE_SHEET, b"account,amount\r\n1930,1349.70\r\n2010,-970.00\r\n"),
]


@pytest.mark.parametrize(("args", "expected"), OUTPUTS)
def test_writes_output(
    books: Path,
    capsysbinary: pytest.CaptureFixture[bytes],
    args: list[str],
    expected: bytes,
) -> None:
    assert main([*args, "-o", "out.csv"]) == 0
    assert (books / "out.csv").read_bytes() == expected
    assert capsysbinary.readouterr() == (b"", b"")


@pytest.mark.usefixtures("books")
@pytest.mark.parametrize(("args", "expected"), OUTPUTS)
def test_writes_to_stdout(
    capsysbinary: pytest.CaptureFixture[bytes], args: list[str], expected: bytes
) -> None:
    assert main(args) == 0
    assert capsysbinary.readouterr() == (expected, b"")


def _check_failure(
    books: Path,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    expected: list[str],
) -> None:
    """Check that a command reports the errors and leaves its output untouched."""
    (books / "earlier.csv").write_bytes(b"earlier")
    assert main([*args, "-o", "out.csv"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err.splitlines() == expected
    assert not (books / "out.csv").exists()
    assert main([*args, "-o", "earlier.csv"]) == 1
    assert (books / "earlier.csv").read_bytes() == b"earlier"


@pytest.mark.parametrize("args", [INCOME_STATEMENT, BALANCE_SHEET])
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (
            ("accounts.csv", "5010,Rent,income\r\n", ""),
            [
                "a_lines.csv:4: error: account 5010 not found in accounts",
                "a_lines.csv:6: error: account 5010 not found in accounts",
            ],
        ),
        (
            ("a_lines.csv", "3001,-500.00", "3001,-490.00"),
            ["a_entries.csv:2: error: entry A 1 sums to 10.00, not zero"],
        ),
        (
            ("b_entries.csv", "B,2,2026", "B,2,2025"),
            [
                "b_entries.csv:3: error: "
                + "date 2025-02-02 is not within 2026-01-01 to 2026-12-31"
            ],
        ),
        (
            ("b_entries.csv", "B,3,", "B,4,2026-02-04,Empty,\r\nB,3,"),
            ["b_entries.csv:4: error: entry B 4 has no lines"],
        ),
        (
            ("a_entries.csv", "sale.pdf", "sales.pdf"),
            ["a_entries.csv:2: error: document documents/sales.pdf not found"],
        ),
        (
            ("more_documents.csv", "reminder.pdf", "missing.pdf"),
            ["more_documents.csv:2: error: document documents/missing.pdf not found"],
        ),
        (
            ("more_documents.csv", "documents/reminder.pdf", "documents"),
            ["more_documents.csv:2: error: document documents not found"],
        ),
        (
            ("more_documents.csv", "A,2,", "A,9,"),
            ["more_documents.csv:2: error: series A, number 9 not found in entries"],
        ),
        (
            ("a_entries.csv", "documents/rent.pdf", ""),
            [
                "a_entries.csv:3: error: "
                + "entry A 2 has additional documents but no source document",
                "more_documents.csv:2: note: additional document here",
            ],
        ),
        (
            # Another way to write the path to the same file.
            ("more_documents.csv", "reminder.pdf", "../documents/rent.pdf"),
            [
                "more_documents.csv:2: error: document documents/../documents/rent.pdf "
                + "is already the source document of entry A 2",
                "a_entries.csv:3: note: source document here",
            ],
        ),
        (
            ("a_lines.csv", "500.00", "x"),
            [
                f"a_lines.csv:{line}: error: "
                + f"amount: {text!r} is not a number with at most two decimals"
                for line, text in ((2, "-x"), (3, "x"))
            ],
        ),
    ],
)
def test_error_in_books(
    books: Path,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    change: tuple[str, str, str],
    expected: list[str],
) -> None:
    name, old, new = change
    replace(books / name, old, new)
    _check_failure(books, capsys, args, expected)


@pytest.mark.parametrize("args", [INCOME_STATEMENT, BALANCE_SHEET])
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (("B,2,", "B,5,"), "4: error: entry B 3 follows a gap: no B 2"),
        (("B,1,", "B,4,"), "3: error: entry B 2 follows a gap: no B 1"),
        (("B,3,", "B,7,"), "4: error: entry B 7 follows a gap: no B 3 to B 6"),
    ],
)
def test_gap_in_numbering(
    books: Path,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    change: tuple[str, str],
    expected: str,
) -> None:
    for name in ("b_entries.csv", "b_lines.csv"):
        replace(books / name, *change)
    assert main([*args, "-o", "out.csv"]) == 1
    assert capsys.readouterr().err.splitlines()[0] == f"b_entries.csv:{expected}"
    assert not (books / "out.csv").exists()


@pytest.mark.parametrize(("args", "expected"), OUTPUTS)
def test_missing_description_is_only_a_warning(
    books: Path,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    expected: bytes,
) -> None:
    replace(books / "b_entries.csv", "Phone bill,", ",")
    assert main([*args, "-o", "out.csv"]) == 0
    assert capsys.readouterr() == (
        "",
        "b_entries.csv:2: warning: entry B 1 has no description\n",
    )
    assert (books / "out.csv").read_bytes() == expected


def test_document_is_relative_to_its_file(books: Path) -> None:
    (books / "tables").mkdir()
    (books / "more_documents.csv").rename(books / "tables" / "more_documents.csv")
    replace(books / "tables" / "more_documents.csv", "documents/", "../documents/")
    args = [arg.replace("more_documents", "tables/more_documents") for arg in BALANCE_SHEET]
    assert main([*args, "-o", "out.csv"]) == 0


def test_entries_can_share_a_document(books: Path) -> None:
    replace(books / "a_entries.csv", "documents/rent.pdf", "documents/sale.pdf")
    replace(books / "more_documents.csv", "reminder.pdf", "payment.pdf")
    assert main([*BALANCE_SHEET, "-o", "out.csv"]) == 0


def test_no_documents_files(books: Path) -> None:
    index = BALANCE_SHEET.index("--documents")
    args = BALANCE_SHEET[:index] + BALANCE_SHEET[index + 3 :]
    assert main([*args, "-o", "out.csv"]) == 0
    assert (books / "out.csv").exists()


class TestOpeningBalanceSheet:
    def test_left_out(self, books: Path) -> None:
        assert main([*BALANCE_SHEET[:-2], "-o", "out.csv"]) == 0
        assert (books / "out.csv").read_bytes() == (
            b"account,amount\r\n1930,349.70\r\n2440,30.00\r\n"
        )

    @pytest.mark.parametrize(
        ("account", "message"),
        [
            ("1931", "account 1931 not found in accounts"),
            ("3001", "account 3001 is not a balance sheet account"),
            ("1930", "account 1930 is already used"),
        ],
    )
    def test_bad_account(
        self,
        books: Path,
        capsys: pytest.CaptureFixture[str],
        account: str,
        message: str,
    ) -> None:
        replace(books / "opening.csv", "2010,", f"{account},")
        assert main([*BALANCE_SHEET, "-o", "out.csv"]) == 1
        lines = capsys.readouterr().err.splitlines()
        assert lines[0] == f"opening.csv:3: error: {message}"
        assert not (books / "out.csv").exists()

    def test_open_year_is_only_a_warning(
        self, books: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        replace(books / "opening.csv", "-970.00", "-870.00")
        assert main([*BALANCE_SHEET, "-o", "out.csv"]) == 0
        assert capsys.readouterr() == (
            "",
            "opening.csv: warning: sums to 100.00, not zero, "
            + "so that year may not be closed\n",
        )
        assert b"2010,-870.00\r\n" in (books / "out.csv").read_bytes()

    def test_warning_is_shown_with_errors(
        self, books: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        replace(books / "opening.csv", "-970.00", "-870.00")
        replace(books / "a_lines.csv", "3001,-500.00", "3001,-490.00")
        assert main(BALANCE_SHEET) == 1
        kinds = [line.split(": ")[1] for line in capsys.readouterr().err.splitlines()]
        assert kinds == ["error", "warning"]

    def test_output_is_next_opening(self, books: Path) -> None:
        """Closing the year makes the output a correct opening balance sheet."""
        with open(books / "accounts.csv", "a", encoding="utf-8", newline="") as f:
            f.write("8999,Result,income\r\n")
        with open(books / "a_entries.csv", "a", encoding="utf-8", newline="") as f:
            f.write("A,4,2026-12-31,Result,\r\n")
        with open(books / "a_lines.csv", "a", encoding="utf-8", newline="") as f:
            f.write("A,4,8999,379.70,\r\nA,4,2010,-379.70,\r\n")
        assert main([*BALANCE_SHEET, "-o", "out.csv"]) == 0
        assert (books / "out.csv").read_bytes() == (
            b"account,amount\r\n1930,1349.70\r\n2010,-1349.70\r\n"
        )


@pytest.mark.usefixtures("books")
def test_output_cannot_be_written(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([*INCOME_STATEMENT, "-o", "missing/out.csv"]) == 1
    assert capsys.readouterr().err == (
        "missing/out.csv: error: No such file or directory\n"
    )


@pytest.mark.usefixtures("books")
def test_bad_date_argument(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as e:
        main([*INCOME_STATEMENT, "--end", "20261231"])
    assert e.value.code == 2
    assert "--end: '20261231' is not a date" in capsys.readouterr().err


@pytest.mark.parametrize("args", [[], ["accounting", "--help"]])
def test_help(args: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    try:
        assert main(args) == 0
    except SystemExit as e:
        assert e.code == 0
    assert capsys.readouterr().out.startswith("usage: redvis")


def test_runs_as_module() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "redvis", "--version"],
        capture_output=True,
        check=True,
        text=True,
    )
    assert result.stdout.startswith("redvis ")
