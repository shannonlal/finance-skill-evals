# finance-skill-evals

A comparable company analysis skill that runs on free public filings from SEC EDGAR.
A comparable company analysis lines up similar public companies by size,
profitability and price.

**Status: in development. Not yet released and not yet evaluated.**

The skill is adapted from `comps-analysis` in
[anthropics/financial-services](https://github.com/anthropics/financial-services),
which is written for paid data services. That paid setup was not tested here.
See [THIRD_PARTY.md](THIRD_PARTY.md) for the exact source and what changed.

## Known issues

- **Workbooks can contain broken formulas.** Claude writes each workbook from
  scratch. In two trial workbooks, one calculated gross margin from its own cell
  (a circular reference) and the other saved a heading as a formula. Claude's own
  checks missed both. Recalculate the workbook and look for errors before relying
  on it.

Licence: Apache-2.0.
