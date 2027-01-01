# Technician Expense Chat

Technicians send a message (Arabic or English) and/or receipt photos. A model on Vaaya's free API extracts
the expenses, the technician confirms them, and the office reviews them.

## Project structure

    expense-chat/
    ├── app.py              entry point and navigation
    ├── logs.py             terminal, file and live on-screen logging
    ├── db.py               SQLAlchemy models and message storage
    ├── extractor.py        model call, response schema, amount checks
    ├── views/
    │   ├── chat.py         technician chat and confirmation
    │   └── expenses.py     office page: table, totals, CSV, receipts
    ├── pyproject.toml      dependencies (managed by uv)
    ├── uv.lock             exact locked versions
    ├── .env.example
    └── .gitignore

## Run (with uv)

Install uv first: https://docs.astral.sh/uv/getting-started/installation/

    cp .env.example .env     # add your API key and a password (Windows: copy)
    uv sync                  # creates .venv and installs the locked versions
    uv run streamlit run app.py

Add a package with `uv add <name>`. Commit `pyproject.toml` and `uv.lock`.

Get a key at https://vaaya.ai/free-llm-api and put it in `.env` only. Text uses `vaaya/free`;
photos use Gemma 4, which accepts images. The free tier has daily and per-minute limits.

## Flow

1. The raw message and photos are saved first (status `received`).
2. The model returns structured data: items (amount, currency, category, description)
   and an optional question.
3. The technician checks the table, fills any blank amount (or replies in the chat),
   and presses Confirm (status `saved`).

Statuses: `received`, `failed`, `review`, `saved`, `cancelled`.

## "Never guess"

- The model must return an empty amount when unsure.
- For text-only messages, code also checks the amount appears in the typed text.
  Amounts written as words are therefore left blank for the technician.
- Receipt amounts cannot be checked by code, so **nothing is saved without confirmation**.

## Logs

Logs appear on screen while a message is processed, in the terminal, and in `app.log`
(follow it with `tail -f app.log`; PowerShell: `Get-Content app.log -Wait`).
The `httpx` lines show each HTTP attempt and its status code, so retries are visible.

## Failures

- The API client retries temporary errors (3 retries, 60 s timeout).
- A failure shows a clear "NOT saved" message with a Try again button, even after a reload.
- The office page lists every unfinished message.

## Data model

`submissions` (one conversation about expenses) has many `attachments` and `expenses`.
Money is stored as integer hundredths. Dates are the submission date in UTC.

## Manual test checklist

- `دفعت 120 بنزين` gives one fuel row of 120 EGP.
- Three expenses in one message give three rows.
- A blurry receipt gives a blank amount and a question.
- A wrong API key shows an error; Try again works after fixing it.

## Live Chat images

![1798825190118](image/README/1798825190118.png)![1798825209930](image/README/1798825209930.png)![1798825223262](image/README/1798825223262.png)
