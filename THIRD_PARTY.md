# Third-party material

## comps-analysis

- Source: https://github.com/anthropics/financial-services
- Commit: `18162e3e891fc005e5e44523e392e73a1a202da8`
- Path: `plugins/vertical-plugins/financial-analysis/skills/comps-analysis/`
- Licence: Apache-2.0. The text is in `LICENSE`. The source repo has no NOTICE file.

| Where it is here | State |
|---|---|
| `experiments/original/comps-analysis/` | Unmodified copy, kept for comparison |
| `plugins/comps-open-data/skills/comps-open-data/SKILL.md` | Modified. See below |

What we changed in our `SKILL.md`:

- New name, description, licence line and requirements.
- Company financials come from SEC EDGAR through a script in this repo, not from paid data services. Users supply share prices.
- Added what to do when the data has gaps, and what public data cannot supply.
- Single lines that named paid sources now refer to SEC filings, and a link to a missing example file is gone.

Everything else is the original text, including issues we know about.

This project is independent. Anthropic does not endorse it.
