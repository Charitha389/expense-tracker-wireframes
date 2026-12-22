# Expense tracker (simulated): Design screens

Task: wireframe the expense list, expense entry and monthly summary screens.
All data is synthetic practice data. No real accounts, credentials or personal information are used.

## Deliverables
| What | Where |
|---|---|
| Wireframes (7 screens, open in any browser) | `output/wireframes.html` |
| Screenshots of each screen and the full page | `output/screenshots/` |
| Validation record (template filled in, 7 cases) | `validation/validation.csv` |
| Generator and validator script | `build.py` |
| Original inputs (untouched) | `input/` |
| Working copy of the input | `work/practice-data-working.csv` |

## Original-to-output workflow
1. `input/practice-data.csv` (original, never edited) is copied to `work/practice-data-working.csv`.
2. `build.py` reads the CSV and renders every number on the wireframes from it: totals, counts, category shares.
3. It writes `output/wireframes.html`, takes screenshots, then runs the validation cases against the generated page and writes `validation/validation.csv`.

To reproduce: `pip install playwright && playwright install chromium`, then `python3 build.py` (Python 3.10+).
Without playwright the HTML and validation still work; only the screenshots are skipped.

## Screens
1. **Expense list**: month switcher, month total, count, rows newest first, add button, bottom tabs.
2. **Add expense**: assigned ID, amount, date, category, optional note, Cancel / Save expense.
3. **Monthly summary**: total, entries, average, largest expense, category bars largest first.
4-7. **States**: empty month (list and summary), invalid entry, and a row with a missing category.

## Input assumptions (from `data-dictionary.csv`)
- 24 records, 5 fields: `expense_id`, `date`, `category`, `amount`, `note`. All dates fall in January 2026.
- `expense_id` is text (`EXPENSE-0001`), so it is never converted to a number.
- `amount` has **no currency or unit** in the dictionary, so screens show plain numbers. A real build would need a decision on currency.
- Categories in the data: Accessories, Electronics, Home, Office. The category list in the entry form uses these four.

## Design decisions
- Greyscale and low fidelity on purpose: the deliverable is layout and content, not styling.
- The month total stays above the list so it remains visible while scrolling.
- The expense ID is assigned by the app (next is `EXPENSE-0025`) so people cannot create duplicates.
- Missing values are flagged on screen ("Missing category") and kept as their own summary group; they are never silently replaced.
- Entry rules: amount must be a number greater than 0; date must be a real ISO date; category must be chosen; note is optional, max 60 characters. The 60-character limit is my own assumption, not from the data.

## Validation summary (details in `validation/validation.csv`)
| ID | Case | Result |
|---|---|---|
| T01 | Normal input: 24 rows, month total 14,466 | PASS |
| T02 | Empty input: February 2026 has no records | PASS |
| T03 | Constraint violation: amount -50, date 2026-02-30, no category | PASS |
| T04 | Summary reconciles with list (category totals = month total, shares = 100%) | PASS |
| T05 | Data fidelity: fields, ID text, order, JSON equals CSV | PASS |
| T06 | Missing value flagged, not replaced (synthetic row `EXPENSE-9001`) | PASS |
| T07 | Boundary values for entry rules | PASS |

"Observed" values come from parsing the generated HTML and running the rule code, not from typing results by hand.

## Changes made to the input
None. The original CSV and JSON are unchanged. One synthetic file was added for T06: `input/synthetic-missing-value.csv` (one clearly labeled test row, not part of the practice data).

## Limitations
- These are static wireframes, not a working app: there is no real navigation, saving or Android code.
- Validation checks that the designs show correct content and rules; it does not include usability testing with people.
- Screens are drawn at one phone size (300 x 600 px) and in one language, with no accessibility review yet.
- Only one month of data exists, so the month switcher's arrows are shown but not exercised beyond the empty February case.
