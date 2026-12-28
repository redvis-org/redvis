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

Documents that belong to an entry in addition to its source document.

```{table_schema} documents
```

## Balance sheet

The closing balance sheet of one year is the opening balance sheet of the next.

```{table_schema} balance_sheet
```

## Income statement

```{table_schema} income_statement
```

[Data Package]: https://datapackage.org/
[definitions]: https://github.com/redvis-org/redvis/tree/main/src/redvis/schemas
[Table Schema]: https://datapackage.org/standard/table-schema/
