# <folder>/CLAUDE.md (example: a database access layer)

Copy this file into a folder where agents work, rename it `CLAUDE.md`, and
keep only what is true and specific to that folder. Claude Code reads it when
it works on files below this folder. Rules for the whole project belong in the
root `CLAUDE.md`, not here.

## What lives here
- `repositories/`: one module per table; functions return domain objects,
  never raw rows.
- `migrations/`: forward-only, numbered `NNNN_description.sql`.
- `tests/`: run against a throwaway database created by the test fixture.

## Commands
- Tests for this folder only: `<targeted test command> db/`
- Create a migration: `<migration command> "<description>"`

## Conventions
- Every query uses parameters; never build SQL by string concatenation.
- Timestamps are stored in UTC; convert at the edges, not here.
- A new repository function comes with a test that hits the real schema.

## Known traps (each one happened at least twice)
- The test fixture reuses the database between tests in a file: clean up
  rows you insert, or tests will pass alone and fail together.
- Renaming a column breaks the previous release during a rolling deploy:
  add the new column, backfill, switch reads, then drop in a later card.

## Changes that need a human
- Any migration that drops or rewrites data.
- Changes to connection pooling or transaction isolation settings.

## Proof expected in a card touching this folder
- Red then green output of the targeted tests.
- For a migration: the up migration applied to a copy of the schema, and the
  rollback plan written in the card.
