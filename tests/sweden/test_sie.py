"""Tests that export books to SIE."""
# pylint: disable=missing-class-docstring,missing-function-docstring

from datetime import date as Date
from pathlib import Path

import pytest
from helpers import BOOKS_ARGS, replace

from redvis import __version__
from redvis.cli import main

COMPANY = (
    "name,registration_number,contact,address,postal_code,city,phone\r\n"
    'Övningsbolaget AB,556334-3689,Åsa Ek,"Box ""1""",123 45,STORSTAD,012-34 56 78\r\n'
)
PREVIOUS_ARGS = ["--opening", "opening.csv", "--previous-income", "previous_income.csv"]
ARGS = ["sweden", "sie", *BOOKS_ARGS, "--company", "company.csv"]
EXPECTED = f"""\
#FLAGGA 0
#PROGRAM "redvis" "{__version__}"
#FORMAT PC8
#GEN {Date.today():%Y%m%d}
#SIETYP 4
#ORGNR 556334-3689
#ADRESS "Åsa Ek" "Box \\"1\\"" "123 45 STORSTAD" "012-34 56 78"
#FNAMN "Övningsbolaget AB"
#RAR 0 20260101 20261231
#RAR -1 20250101 20251231
#KPTYP EUBAS97
#KONTO 1930 "Bank"
#SRU 1930 7281
#KONTO 2010 "Equity"
#KONTO 2440 "Unpaid invoices"
#KONTO 3001 "Sales"
#SRU 3001 7410
#SRU 3001 7411
#KONTO 5010 "Rent"
#KONTO 6212 "Phone"
#IB 0 1930 1000
#IB 0 2010 -970
#IB 0 2440 -30
#UB 0 1930 1349.70
#UB 0 2010 -970
#IB -1 1930 5.50
#IB -1 2010 -5.50
#UB -1 1930 1000
#UB -1 2010 -970
#UB -1 2440 -30
#RES 0 3001 -500
#RES 0 5010 120.30
#RES -1 3001 -400
#RES -1 5010 400
#VER A 1 20260101 "Sale"
{{
#TRANS 3001 {{}} -500 "" "Försäljning \\"special\\""
#TRANS 1930 {{}} 500
}}
#VER A 2 20260630 "Rent"
{{
#TRANS 5010 {{}} 60.10
#TRANS 1930 {{}} -60.10
}}
#VER A 3 20261231 "Rent"
{{
#TRANS 5010 {{}} 60.20
#TRANS 1930 {{}} -60.20
}}
#VER B 1 20260201 "Phone bill"
{{
#TRANS 6212 {{}} 125
#TRANS 1930 {{}} -125
}}
#VER B 2 20260202 "Phone bill refunded"
{{
#TRANS 6212 {{}} -125
#TRANS 1930 {{}} 125
}}
#VER B 3 20260203 "Old invoice paid"
{{
#TRANS 2440 {{}} 30
#TRANS 1930 {{}} -30
}}
"""


@pytest.fixture(autouse=True)
def sie_files(books: Path) -> None:
    """Add the files that only the SIE export needs to the books."""
    files = {
        "company.csv": COMPANY,
        "sru_codes.csv": "account,code\r\n3001,7410\r\n1930,7281\r\n3001,7411\r\n",
        "previous_income.csv": "account,amount\r\n3001,-400.00\r\n5010,400.00\r\n",
        "previous_opening.csv": "account,amount\r\n1930,5.50\r\n2010,-5.50\r\n",
    }
    for name, content in files.items():
        (books / name).write_bytes(content.encode())


def _export(path: Path, *args: str) -> list[str]:
    """Export to SIE and return the lines of the file."""
    assert main([*ARGS, *args, "-o", "out.se"]) == 0
    content = (path / "out.se").read_bytes().decode("cp437")
    assert content.endswith("\r\n")
    return content.removesuffix("\r\n").split("\r\n")


def test_everything(books: Path) -> None:
    replace(books / "a_lines.csv", "-500.00,", '-500.00,"Försäljning ""special"""')
    # The order in the file does not matter, but SIE requires that of the numbers.
    replace(books / "a_entries.csv", "A,3,2026-12-31,Rent,\r\n", "")
    replace(books / "a_entries.csv", "A,1,", "A,3,2026-12-31,Rent,\r\nA,1,")
    lines = _export(
        books,
        *PREVIOUS_ARGS,
        *("--previous-opening", "previous_opening.csv"),
        *("--sru-codes", "sru_codes.csv"),
    )
    assert lines == EXPECTED.splitlines()


def test_new_business_with_only_a_name(books: Path) -> None:
    header, _ = COMPANY.split("\r\n", 1)
    (books / "company.csv").write_text(f"{header}\nTest AB,,,,,,\n", encoding="utf-8")
    labels = {line.split(" ")[0] for line in _export(books)}
    assert labels == {
        *("#FLAGGA", "#PROGRAM", "#FORMAT", "#GEN", "#SIETYP", "#FNAMN", "#RAR"),
        *("#KPTYP", "#KONTO", "#UB", "#RES", "#VER", "{", "#TRANS", "}"),
    }
    assert not any(" -1 " in line for line in _export(books) if line[1:4] == "RAR")


def test_missing_description(
    books: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    replace(books / "b_entries.csv", "Phone bill,", ",")
    assert '#VER B 1 20260201 ""' in _export(books)
    assert capsys.readouterr().err == (
        "b_entries.csv:2: warning: entry B 1 has no description\n"
    )


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ([], "#RAR -1 20250101 20251231"),
        (["--previous-begin", "2024-07-01"], "#RAR -1 20240701 20251231"),
    ],
)
def test_year_before(books: Path, args: list[str], expected: str) -> None:
    assert expected in _export(books, *PREVIOUS_ARGS, *args)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (
            ("company.csv", "556334-3689", "5563343689"),
            "company.csv:2: error: registration_number: '5563343689' is not in the form "
            + "123456-7890",
        ),
        (
            ("company.csv", "STORSTAD", "Łódź"),
            "company.csv:2: error: city: 'Ł' does not exist in the character set of "
            + "SIE files",
        ),
        (
            ("a_entries.csv", "Sale", "Sale – cash"),
            "a_entries.csv:2: error: description: '–' does not exist in the character "
            + "set of SIE files",
        ),
        (
            ("accounts.csv", "Rent", '"Rent\nand heating"'),
            "accounts.csv:6: error: name: line breaks and other control characters are "
            + "not allowed in a SIE file",
        ),
        (
            ("a_lines.csv", "-500.00,", "-500.00,C:\\"),
            "a_lines.csv:2: error: description: a backslash cannot be last or before a "
            + "quotation mark in a SIE file",
        ),
        (
            ("sru_codes.csv", "1930,", "1931,"),
            "sru_codes.csv:3: error: account 1931 not found in accounts",
        ),
        (
            ("previous_income.csv", "5010,", "1930,"),
            "previous_income.csv:3: error: account 1930 is not an income statement "
            + "account",
        ),
        (
            ("company.csv", COMPANY.split("\r\n")[1], ""),
            "company.csv:2: error: expected 7 columns, found 0",
        ),
        (
            ("company.csv", COMPANY.split("\r\n")[1] + "\r\n", ""),
            "company.csv: error: expected one company, found 0",
        ),
    ],
)
def test_error(
    books: Path,
    capsys: pytest.CaptureFixture[str],
    change: tuple[str, str, str],
    expected: str,
) -> None:
    name, old, new = change
    replace(books / name, old, new)
    args = [*ARGS, *PREVIOUS_ARGS, "--sru-codes", "sru_codes.csv", "-o", "out.se"]
    assert main(args) == 1
    assert capsys.readouterr().err.splitlines() == [expected]
    assert not (books / "out.se").exists()


def test_errors_in_all_files_are_reported_together(
    books: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    replace(books / "company.csv", "Övningsbolaget AB", "")
    replace(books / "a_lines.csv", "-500.00", "x")
    assert main(ARGS) == 1
    places = [line.split(": ")[0] for line in capsys.readouterr().err.splitlines()]
    assert places == ["company.csv:2", "a_lines.csv:2"]


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (PREVIOUS_ARGS[:2], "must be given together"),
        (PREVIOUS_ARGS[2:], "must be given together"),
        (["--previous-opening", "previous_opening.csv"], "need --opening"),
        ([*PREVIOUS_ARGS, "--previous-begin", "2026-01-01"], "must be before --begin"),
    ],
)
def test_options_that_do_not_fit_together(
    capsys: pytest.CaptureFixture[str], args: list[str], message: str
) -> None:
    with pytest.raises(SystemExit) as e:
        main([*ARGS, *args])
    assert e.value.code == 2
    assert message in capsys.readouterr().err
