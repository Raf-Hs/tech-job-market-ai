# ADR 0005: FX conversion and plausibility bounds for salaries

## Status
Accepted (2026-12-04).

## Context
Postings state salaries in many currencies and periods, and regex extraction
occasionally mistakes a bare number range for an amount. Comparing raw values
would mix currencies and let parse errors dominate medians.

## Decision
- Annualise by period (2,080 hours, 260 days, 52 weeks, 26 biweekly, 12 months).
- Convert with the World Bank official exchange rate (`PA.NUS.FCRF`).
- Flag observations outside 5,000-1,500,000 USD per year as implausible.
- Publish country salary medians only with at least 10 observations.

Raw values are retained in the fact table with the flag; nothing is deleted.

## Consequences
- Medians are robust to obvious parse errors while remaining auditable.
- The bounds are judgement calls and may exclude genuine extreme salaries.
- Exchange rates are annual averages, not PPP; a PPP factor is ingested for
  context but not used for the headline comparison.
- Disclosed salaries remain a self-selected subset of postings.
