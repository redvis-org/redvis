"""Export books to SIE, the Swedish standard format for accounting data.

This follows version 4C of the format, and writes files of type 4 (export).
"""

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import date as Date
from datetime import timedelta
from decimal import Decimal

from redvis import __version__
from redvis.accounting.books import Books
from redvis.accounting.statements import balance_sheet, income_statement
from redvis.errors import Error, RedvisError
from redvis.tables import Row, Value

_ENCODING = "cp437"


def _find_problem(text: str) -> str | None:
    """Return why a text cannot be written in a SIE file, or None if it can."""
    if re.search(r"[\x00-\x1f\x7f]", text):
        return "line breaks and other control characters are not allowed in a SIE file"
    if re.search(r'\\("|$)', text):
        return "a backslash cannot be last or before a quotation mark in a SIE file"
    for character in text:
        try:
            character.encode(_ENCODING)
        except UnicodeEncodeError:
            return f"{character!r} does not exist in the character set of SIE files"
    return None


def _check_texts(rows: Iterable[Row], columns: Iterable[str]) -> list[Error]:
    errors: list[Error] = []
    for row in rows:
        for column in columns:
            value = row.values[column]
            problem = None if value is None else _find_problem(str(value))
            if problem is not None:
                errors.append(row.error(f"{column}: {problem}"))
    return errors


def _check(books: Books, company: Row, sru_codes: Iterable[Row]) -> list[Error]:
    """Check what SIE requires in addition to what redvis always does."""
    errors = _check_texts([company], company.values)
    number = company.values["registration_number"]
    if number is not None and not re.fullmatch(r"[0-9]{6}-[0-9]{4}", str(number)):
        errors.append(
            company.error(f"registration_number: {number!r} is not in the form 123456-7890")
        )
    errors += _check_texts(books.accounts, ["number", "name"])
    errors += _check_texts(sru_codes, ["code"])
    errors += _check_texts(books.entries, ["series", "description"])
    errors += _check_texts(books.lines, ["description"])
    return errors


def _text(value: Value) -> str:
    """Format a text. A missing one becomes an empty text."""
    text = "" if value is None else str(value).replace('"', r"\"")
    return f'"{text}"'


def _code(value: Value) -> str:
    """Format a code, such as an account number, with quotation marks if needed."""
    code = str(value)
    return code if re.fullmatch(r"[A-Za-z0-9]+", code) else _text(code)


def _date(date: Date) -> str:
    return date.strftime("%Y%m%d")


def _amount(amount: Decimal) -> str:
    """Format an amount, without decimals if it is whole."""
    # Adding zero turns -0.00 into 0.00.
    return f"{amount + 0:.2f}".removesuffix(".00")


def _header(company: Row, generated: Date) -> list[str]:
    records = [
        "#FLAGGA 0",
        f"#PROGRAM {_text('redvis')} {_text(__version__)}",
        "#FORMAT PC8",
        f"#GEN {_date(generated)}",
        "#SIETYP 4",
    ]
    if company.values["registration_number"] is not None:
        records.append(f"#ORGNR {company.get('registration_number', str)}")
    postal_address = " ".join(
        str(company.values[column])
        for column in ("postal_code", "city")
        if company.values[column] is not None
    )
    address = [
        company.values["contact"],
        company.values["address"],
        postal_address or None,
        company.values["phone"],
    ]
    if any(address):
        records.append(f"#ADRESS {' '.join(map(_text, address))}")
    records.append(f"#FNAMN {_text(company.get('name', str))}")
    return records


def _years(books: Books, previous_begin: Date | None) -> list[str]:
    records = [f"#RAR 0 {_date(books.begin)} {_date(books.end)}"]
    if previous_begin is not None:
        previous_end = books.begin - timedelta(days=1)
        records.append(f"#RAR -1 {_date(previous_begin)} {_date(previous_end)}")
    return records


def _accounts(books: Books, sru_codes: Iterable[Row]) -> list[str]:
    codes: dict[str, list[str]] = defaultdict(list)
    for row in sru_codes:
        codes[row.get("account", str)].append(row.get("code", str))
    records: list[str] = []
    for account in sorted(books.accounts, key=lambda row: row.get("number", str)):
        number = account.get("number", str)
        records.append(f"#KONTO {_code(number)} {_text(account.get('name', str))}")
        records += [f"#SRU {_code(number)} {_code(code)}" for code in codes[number]]
    return records


def _balances(label: str, year: int, amounts: Mapping[str, Decimal]) -> list[str]:
    return [
        f"#{label} {year} {_code(account)} {_amount(amount)}"
        for account, amount in sorted(amounts.items())
        if amount != 0
    ]


def _amounts(statement: Iterable[Row]) -> dict[str, Decimal]:
    return {row.get("account", str): row.get("amount", Decimal) for row in statement}


def _entries(books: Books) -> list[str]:
    """Return the entries, in the order of their numbers within each series."""
    lines: dict[tuple[Value, ...], list[Row]] = defaultdict(list)
    for line in books.lines:
        lines[line.key(("series", "number"))].append(line)

    records: list[str] = []
    for entry in sorted(
        books.entries, key=lambda row: (row.get("series", str), row.get("number", int))
    ):
        records.append(
            f"#VER {_code(entry.get('series', str))} {entry.get('number', int)} "
            f"{_date(entry.get('date', Date))} {_text(entry.get('description', str))}"
        )
        records.append("{")
        for line in lines[entry.key(("series", "number"))]:
            record = (
                f"#TRANS {_code(line.get('account', str))} {{}} "
                f"{_amount(line.get('amount', Decimal))}"
            )
            description = line.values["description"]
            if description is not None:
                # The empty text is the date, which is that of the entry.
                record += f' "" {_text(description)}'
            records.append(record)
        records.append("}")
    return records


def _one_year_before(date: Date) -> Date:
    try:
        return date.replace(year=date.year - 1)
    except ValueError:  # 29 February
        return date.replace(year=date.year - 1, day=28)


def make_sie(
    books: Books,
    company: Row,
    sru_codes: list[Row],
    *,
    previous_begin: Date | None = None,
    generated: Date,
) -> bytes:
    """Return the books as the contents of a SIE file.

    The year before is included if the books have an opening balance sheet or an
    income statement from it.

    Args:
        books: The books of the financial year.
        company: The company that they belong to.
        sru_codes: The SRU codes of the accounts.
        previous_begin: First day of the year before, by default one year before the
            first day of the books.
        generated: The date to give as the one when the file was made.

    Returns:
        The contents of the file, in the character set that SIE requires.

    Raises:
        RedvisError: If something in the books cannot be written in a SIE file.
    """
    errors = _check(books, company, sru_codes)
    if errors:
        raise RedvisError(errors)

    if not books.opening and not books.previous_income:
        previous_begin = None
    elif previous_begin is None:
        previous_begin = _one_year_before(books.begin)

    opening = _amounts(books.opening)
    records = [
        *_header(company, generated),
        *_years(books, previous_begin),
        # Every chart since 1997 counts as this type, but without it a program
        # must assume the one from 1995.
        "#KPTYP EUBAS97",
        *_accounts(books, sru_codes),
        *_balances("IB", 0, opening),
        *_balances("UB", 0, balance_sheet(books)),
        *_balances("IB", -1, _amounts(books.previous_opening)),
        *_balances("UB", -1, opening),
        *_balances("RES", 0, income_statement(books)),
        *_balances("RES", -1, _amounts(books.previous_income)),
        *_entries(books),
    ]
    return "".join(f"{record}\r\n" for record in records).encode(_ENCODING)
