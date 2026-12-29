"""Correct books, and ways to change them, that several tests share."""

from pathlib import Path

FILES = {
    "accounts.csv": (
        "number,name,statement\r\n"
        "1930,Bank,balance\r\n"
        "2010,Equity,balance\r\n"
        "2440,Unpaid invoices,balance\r\n"
        "3001,Sales,income\r\n"
        "5010,Rent,income\r\n"
        "6212,Phone,income\r\n"
    ),
    "a_entries.csv": (
        "series,number,date,description,document\r\n"
        "A,1,2026-01-01,Sale,documents/sale.pdf\r\n"
        "A,2,2026-06-30,Rent,documents/rent.pdf\r\n"
        "A,3,2026-12-31,Rent,\r\n"
    ),
    "b_entries.csv": (
        "series,number,date,description,document\r\n"
        "B,1,2026-02-01,Phone bill,\r\n"
        "B,2,2026-02-02,Phone bill refunded,\r\n"
        "B,3,2026-02-03,Old invoice paid,\r\n"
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
        "B,3,2440,30.00,\r\n"
        "B,3,1930,-30.00,\r\n"
    ),
    "documents.csv": (
        "series,number,document\r\n"
        "A,1,documents/payment.pdf\r\n"
    ),
    "more_documents.csv": (
        "series,number,document\r\n"
        "A,2,documents/reminder.pdf\r\n"
    ),
    "opening.csv": (
        "account,amount\r\n"
        "1930,1000.00\r\n"
        "2010,-970.00\r\n"
        "2440,-30.00\r\n"
    ),
    "documents/sale.pdf": "",
    "documents/rent.pdf": "",
    "documents/payment.pdf": "",
    "documents/reminder.pdf": "",
}
BOOKS_ARGS = [
    *("--begin", "2026-01-01", "--end", "2026-12-31"),
    *("--accounts", "accounts.csv"),
    *("--entries", "a_entries.csv", "b_entries.csv"),
    *("--lines", "a_lines.csv", "b_lines.csv"),
    *("--documents", "documents.csv", "more_documents.csv"),
]


def replace(path: Path, old: str, new: str) -> None:
    """Replace text that must be in a file."""
    content = path.read_bytes()
    assert old.encode() in content
    path.write_bytes(content.replace(old.encode(), new.encode()))
