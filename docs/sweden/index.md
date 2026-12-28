# Sweden

:::{note}
This page is a draft.
:::

## SIE export

`redvis sweden sie` exports the books of a financial year to [SIE], the format that
Swedish accounting programs use to exchange data. The file is of type 4, which has
all entries as well as the balances, and follows version 4C of the format.

To include the year before, give both its closing balance sheet, as `--opening`, and
its income statement, as `--previous-income`. The accounts that they use must also be
in this year's accounts table.

SIE has some rules of its own, which redvis checks:

- The registration number of the company, if there is one, is in the form
  `123456-7890`.
- Texts have no line breaks, and only characters in the character set that SIE uses,
  codepage 437. It has the Swedish letters, but not `€` or `–`, for example.
- A backslash in a text is not last or before a quotation mark.

## SRU codes

SRU codes say which field of the tax return each account belongs to. An account can
have several. The table is optional.

```{table_schema} sru_codes
:package: redvis.countries.sweden
```

[SIE]: https://sie.se/in-english/
