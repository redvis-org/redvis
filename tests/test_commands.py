"""Tests that run whole commands and look at what they leave behind."""
# pylint: disable=missing-class-docstring,missing-function-docstring,redefined-outer-name

import subprocess
import sys
from pathlib import Path

import pytest

from redvis.cli import main

FILES = {
    "accounts.csv": (
        "number,name,statement\r\n"
        "1930,Bank,balance\r\n"
        "3001,Sales,income\r\n"
        "5010,Rent,income\r\n"
        "6212,Phone,income\r\n"
    ),
    "a_entries.csv": (
        "series,number,date,description,document\r\n"
        "A,1,2026-01-01,Sale,\r\n"
        "A,2,2026-06-30,Rent,\r\n"
        "A,3,2026-12-31,Rent,\r\n"
    ),
    "b_entries.csv": (
        "series,number,date,description,document\r\n"
        "B,1,2026-02-01,Phone bill,\r\n"
        "B,2,2026-02-02,Phone bill refunded,\r\n"
    ),
    "a_lines.csv": (
        "series,number,account,amount,description\r\n"
        "A,1,3001,-500.00,\r\n"
        "A,1,1930,500.00,\r\n"
        "A,2,5010,60.10,\r\n"
        "A,2,1930,-60.10,\r\n"
        "A,3,5010,60.20,\r\n"
        "A,3,1930,-60.20,\r\n"
    ),
    "b_lines.csv": (
        "series,number,account,amount,description\r\n"
        "B,1,6212,125.00,\r\n"
        "B,1,1930,-125.00,\r\n"
        "B,2,6212,-125.00,\r\n"
        "B,2,1930,125.00,\r\n"
    ),
}
ARGS = [
    "accounting",
    "income-statement",
    *("--begin", "2026-01-01", "--end", "2026-12-31"),
    *("--accounts", "accounts.csv"),
    *("--entries", "a_entries.csv", "b_entries.csv"),
    *("--lines", "a_lines.csv", "b_lines.csv"),
]
EXPECTED = b"account,amount\r\n3001,-500.00\r\n5010,120.30\r\n"


@pytest.fixture
def books(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a directory with correct books, which is also the current one."""
    for name, content in FILES.items():
        (tmp_path / name).write_bytes(content.encode())
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _replace(path: Path, old: str, new: str) -> None:
    content = path.read_bytes()
    assert old.encode() in content
    path.write_bytes(content.replace(old.encode(), new.encode()))


class TestIncomeStatement:
    def test_writes_output(
        self, books: Path, capsysbinary: pytest.CaptureFixture[bytes]
    ) -> None:
        assert main([*ARGS, "-o", "out.csv"]) == 0
        assert (books / "out.csv").read_bytes() == EXPECTED
        assert capsysbinary.readouterr() == (b"", b"")

    @pytest.mark.usefixtures("books")
    def test_writes_to_stdout(self, capsysbinary: pytest.CaptureFixture[bytes]) -> None:
        assert main(ARGS) == 0
        assert capsysbinary.readouterr() == (EXPECTED, b"")

    @pytest.mark.parametrize(
        ("name", "old", "new", "expected"),
        [
            (
                "accounts.csv",
                "5010,Rent,income\r\n",
                "",
                [
                    "a_lines.csv:4: error: account 5010 not found in accounts",
                    "a_lines.csv:6: error: account 5010 not found in accounts",
                ],
            ),
            (
                "a_lines.csv",
                "3001,-500.00",
                "3001,-490.00",
                ["a_entries.csv:2: error: entry A 1 sums to 10.00, not zero"],
            ),
            (
                "b_entries.csv",
                "B,2,2026",
                "B,2,2025",
                [
                    "b_entries.csv:3: error: "
                    + "date 2025-02-02 is not within 2026-01-01 to 2026-12-31"
                ],
            ),
            (
                "b_entries.csv",
                "B,2,2026-02-02,Phone bill refunded,\r\n",
                "B,2,2026-02-02,Phone bill refunded,\r\nB,3,2026-02-03,Empty,\r\n",
                ["b_entries.csv:4: error: entry B 3 has no lines"],
            ),
            (
                "a_lines.csv",
                "500.00",
                "x",
                [
                    f"a_lines.csv:{line}: error: "
                    + f"amount: {text!r} is not a number with at most two decimals"
                    for line, text in ((2, "-x"), (3, "x"))
                ],
            ),
        ],
    )
    def test_error_leaves_output_untouched(  # pylint: disable=too-many-arguments
        self,
        books: Path,
        capsys: pytest.CaptureFixture[str],
        *,
        name: str,
        old: str,
        new: str,
        expected: list[str],
    ) -> None:
        _replace(books / name, old, new)
        (books / "earlier.csv").write_bytes(b"earlier")
        assert main([*ARGS, "-o", "out.csv"]) == 1
        output = capsys.readouterr()
        assert output.out == ""
        assert output.err.splitlines() == expected
        assert not (books / "out.csv").exists()
        assert main([*ARGS, "-o", "earlier.csv"]) == 1
        assert (books / "earlier.csv").read_bytes() == b"earlier"

    @pytest.mark.usefixtures("books")
    def test_output_cannot_be_written(self, capsys: pytest.CaptureFixture[str]) -> None:
        assert main([*ARGS, "-o", "missing/out.csv"]) == 1
        assert capsys.readouterr().err == (
            "missing/out.csv: error: No such file or directory\n"
        )

    @pytest.mark.usefixtures("books")
    def test_bad_date_argument(self, capsys: pytest.CaptureFixture[str]) -> None:
        with pytest.raises(SystemExit) as e:
            main([*ARGS, "--end", "20261231"])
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
