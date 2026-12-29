# Tables

:::{note}
This page is a draft.
:::

Each table is a CSV file with a header row. The entries, lines and documents
tables can each be split into several files, for example one per series.

Each table has a [definition in JSON][definitions] that follows [Table Schema],
part of version 2 of the [Data Package] standard. The descriptions below are
generated from these definitions, and redvis checks every file it reads against
them.

The files are in UTF-8, with the columns in the order shown here. Amounts have a
decimal point and at most two decimals, such as `-125.00`.

## Accounts

```{table_schema} accounts
```

## Entries

```{table_schema} entries
```

## Lines

```{table_schema} lines
```

## Documents

Documents that belong to an entry in addition to its source document, which is in
the entries table. This table is optional.

```{table_schema} documents
```

## Balance sheet

The closing balance sheet of one year is the opening balance sheet of the next.

```{table_schema} balance_sheet
```

## Income statement

```{table_schema} income_statement
```

## Company

The details of the company that the files are about, on a single row.

```{table_schema} company
```

## Other rules

Some rules cannot be expressed in the definitions. redvis checks these too:

- Every entry has lines, and they sum to zero.
- The date of every entry is within the period that the books are for.
- The numbers in each series start at 1 and have no gaps.
- Every source document and every additional document exists.
- An entry with additional documents has a source document.
- The source document of an entry is not also one of its additional documents.
- A balance sheet has only accounts that belong to the balance sheet, and an income
  statement only those that belong to the income statement.
- The company table has exactly one row.

If any of these rules is broken, there is an error and no output. There is only a
warning, and the output is still written, if:

- An entry has no description. Every entry should have one, but books from other
  programs may lack it.
- An opening balance sheet does not sum to zero. This is normal until the year
  before is closed, because its result is not yet part of equity.

[Data Package]: https://datapackage.org/
[definitions]: https://github.com/redvis-org/redvis/tree/main/src/redvis/schemas
[Table Schema]: https://datapackage.org/standard/table-schema/
