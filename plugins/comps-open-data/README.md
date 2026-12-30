# comps-open-data

Builds a comparable company analysis in Excel from free public filings. It lines up
similar US-listed companies by size, profitability and price.

**Version 0.1.0. Not yet evaluated.** Check every figure before you rely on it.

Install it in Claude Code:

```text
/plugin install comps-open-data --marketplace shannonlal/finance-skill-evals
```

## What it runs and where it connects

- `scripts/fetch_sec.py`, a Python script with no extra packages. It downloads company
  filings data from `data.sec.gov` and the ticker list from `www.sec.gov`.
- Claude may also open individual filings on `www.sec.gov` to check a figure.
- SEC asks for a name and email with every request. You set your own in
  `SEC_USER_AGENT`, and it is sent only to SEC.
- Downloads are saved in a `cache` folder where you are working.

## What you need

- Python 3.11 or later, and the `openpyxl` package to write the workbook
- Network access to the two SEC sites above
- Share prices with their dates. The skill asks for them and does not look them up

Setup, limits and known issues are in the
[main README](https://github.com/shannonlal/finance-skill-evals).

Adapted from `comps-analysis` in anthropics/financial-services (Apache-2.0). This project
is independent, and Anthropic does not endorse it.
