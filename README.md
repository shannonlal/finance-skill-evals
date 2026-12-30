# finance-skill-evals

Finance skills for Claude Code and Codex that run on free public data, and an open
evaluation of how accurate and repeatable they are.

| Skill | What it does | Version | Status |
|---|---|---|---|
| [comps-open-data](plugins/comps-open-data) | Comparable company analysis from SEC filings | 0.1.0 | Not yet evaluated |

A comparable company analysis lines up similar public companies by size,
profitability and price.

## Install

Claude Code:

```bash
claude plugin marketplace add shannonlal/finance-skill-evals
claude plugin install comps-open-data@finance-skill-evals
```

Codex:

```bash
codex plugin marketplace add shannonlal/finance-skill-evals
codex plugin add comps-open-data@finance-skill-evals
```

## Set up

You need Python 3.11 or later. Install the package that writes Excel files:

```bash
python3 -m pip install openpyxl
```

SEC asks for a name and email with every request. Set yours before you start:

```bash
export SEC_USER_AGENT="Your Name you@example.com"
```

The session must be allowed to reach `data.sec.gov` and `www.sec.gov`. Some setups,
including Codex's default sandbox, block network access until you turn it on.

## Use

```text
/comps-open-data:comps-open-data Build a comps for TXN and ADI as of 2026-09-30.
```

It asks you for share prices. It does not look them up.

## What it cannot do

- Supply share prices or analyst forecasts, so no forward multiples
- Private companies, or companies that do not file 10-K and 10-Q reports
- Banks and insurers, where EBITDA is not meaningful
- Companies with several share classes, without a manual check of the share count

## Known issues

This version changes where the data comes from and little else. These issues are left in
on purpose, so the evaluation can measure how much they matter.

- **Workbooks can contain broken formulas.** Claude writes each workbook from
  scratch. In two trial workbooks, one calculated gross margin from its own cell
  (a circular reference) and the other saved a heading as a formula. Claude's own
  checks missed both. Recalculate the workbook and look for errors before relying
  on it.
- **EBITDA has two definitions.** The instructions allow gross profit + D&A or operating
  income + D&A. Only the second is EBITDA.
- **An example table breaks the skill's own check.** Two of its three rows show EBITDA
  margin above gross margin.
- **One check is too strong.** Gross margin above EBITDA margin is called "always true by
  definition". It can fail when D&A is larger than operating expenses.
- **Preferred stock is not collected.** The SEC script does not look for it or for its
  dividends, and gives no warning. For Microchip that leaves out $1,485 million of
  enterprise value and $111 million of dividends a year. In one trial Claude found both
  by reading the filings, but do not count on that. Check each company's 10-Q.
- **Enterprise value is loosely defined,** as market cap + net debt. Minority interest and
  preferred stock are not mentioned.
- **Revenue and growth periods are left open,** so two runs can choose different ones.
- **One formula example turns an error into a zero.**

## Credits

`comps-open-data` is adapted from `comps-analysis` in
[anthropics/financial-services](https://github.com/anthropics/financial-services),
which is written for paid data services. That paid setup was not tested here.
See [THIRD_PARTY.md](THIRD_PARTY.md) for the exact source and what changed. This project
is independent, and Anthropic does not endorse it.

Nothing here is investment advice.

Licence: Apache-2.0.
