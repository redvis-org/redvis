# Entries and lines

:::{note}
This page is a draft.
:::

## Terminology

Entry
: A journal entry: the numbered, dated record of one business event. An entry
  consists of two or more lines, and its debits equal its credits.

Line
: One row of an entry: an account and an amount, either debit or credit.

Series
: A sequence of entries that are numbered together.

Source document
: The main evidence for an entry, such as an invoice or a receipt. An entry has at
  most one. It should have one whenever there is one, but some entries, such as
  corrections, may have none.

Additional document
: Further evidence for an entry that has a source document, such as the receipts
  behind a payment that covers several purchases. An entry can have any number.

Documents belong to the entry as a whole, not to its lines. Several entries can have
the same document, such as an invoice that is first booked and later paid.

"Entry" always means the whole journal entry, never a single line.

### Swedish equivalents

redvis grew out of Swedish accounting. Its general concepts are drawn from
Swedish practice, with the aim that they hold in other countries too. These are
the Swedish words behind the terms on this page.

| redvis          | Swedish             |
| --------------- | ------------------- |
| entry           | verifikation        |
| line            | rad, kontering      |
| series          | verifikationsserie  |
| entry number    | verifikationsnummer |
| source document | underlag            |
| assets          | tillgångar          |
| liabilities     | skulder             |
| equity          | eget kapital        |
| income          | intäkter            |
| expenses        | kostnader           |

Some Nordic accounting software calls an entry a "voucher" in English. redvis
does not use that term.

## Plus and minus

For assets, liabilities and equity, the sign of an amount says who owes whom:

- **Plus is debit**, from Latin *debere*, "to owe". The account owes the
  business.
- **Minus is credit**, from Latin *credere*, "to trust". The account has trusted
  the business with something, so the business owes the account.

| Kind of account | Normally | Because                                              |
| --------------- | -------- | ---------------------------------------------------- |
| Assets          | plus     | The bank owes the business the money in the account. |
| Liabilities     | minus    | The business owes its lenders and suppliers.         |
| Equity          | minus    | The business owes its owners.                        |

Income and expenses are changes in equity, recorded in accounts of their own
during the year. Income increases equity, so it is normally minus, like equity.
Expenses reduce equity, so they are normally plus.

A sale of 100 that is paid to the bank is therefore two lines. The bank owes the
business 100 more, and since nobody else has a claim on that money, the business
owes its owners 100 more. The lines sum to zero:

| Account | Amount  |
| ------- | ------- |
| Bank    | 100.00  |
| Sales   | -100.00 |
