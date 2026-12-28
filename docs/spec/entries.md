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
: The evidence for an entry, such as an invoice or a receipt.

"Entry" always means the whole journal entry, never a single line.

### Swedish equivalents

redvis grew out of Swedish accounting. Its general concepts are drawn from
Swedish practice, with the aim that they hold in other countries too. These are
the Swedish words behind the terms above.

| redvis          | Swedish             |
| --------------- | ------------------- |
| entry           | verifikation        |
| line            | rad, kontering      |
| series          | verifikationsserie  |
| entry number    | verifikationsnummer |
| source document | underlag            |

Some Nordic accounting software calls an entry a "voucher" in English. redvis
does not use that term.

## Plus and minus

The sign of an amount says who owes whom:

- **Plus is debit**, from Latin *debere*, "to owe". The account owes the
  business.
- **Minus is credit**, from Latin *credere*, "to trust". The account has trusted
  the business with something, so the business owes the account.

| Kind of account | Normally | Because                                              |
| --------------- | -------- | ---------------------------------------------------- |
| Assets          | plus     | The bank owes the business the money in the account. |
| Debts           | minus    | The business owes its lenders and suppliers.         |
| Equity          | minus    | The business owes its owners.                        |
| Income          | minus    | It increases what the business owes its owners.      |
| Costs           | plus     | They reduce what the business owes its owners.       |

A sale of 100 that is paid to the bank is therefore two lines, which sum to
zero:

| Account | Amount  |
| ------- | ------- |
| Bank    | 100.00  |
| Sales   | -100.00 |
