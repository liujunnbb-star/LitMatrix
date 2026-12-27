# LitMatrix notes format

Each note is a Markdown file. Metadata can be in YAML-like frontmatter:

```markdown
---
key: smith2024
title: Robust Navigation with Seeds
year: 2024
venue: NeurIPS
method: SeedNav
datasets: [NavHard, NavEasy]
metrics: [success_rate, collision_rate]
limitations: Only simulated environments.
---
```

or bullet `key: value` lines anywhere in the file (frontmatter wins if both exist):

```markdown
- key: wang2022
- title: Efficient Trajectory Prediction
- year: 2022
- datasets: TrajSet, TrajTest
- metrics: accuracy，latency
```

Recognized keys: `key`, `title`, `year`, `venue`, `method`, `datasets`, `metrics`, `limitations`, `url`, `code`, `notes`. Unknown keys are ignored.

List values (`datasets`, `metrics`) accept brackets `[a, b]` and separators `,`, `，`, `;`, `；`, `、`. A missing `key` falls back to the filename stem.

## Checks

| Code | Severity | Trigger |
|---|---|---|
| `DUPLICATE_KEY` | ERROR | two notes share a key |
| `MISSING_TITLE` | ERROR | no `title` |
| `MISSING_FIELD` | WARN | missing `year`, `method`, `datasets`, or `metrics` |
| `MISSING_LIMITATIONS` | WARN | no `limitations` |
| `DUPLICATE_TITLE` | WARN | same normalized title on two notes (excluding punctuation/case) |
| `INVALID_YEAR` | WARN | year is not 4 digits in 1900..next year |

## Exports

- `matrix.md`: key, year, venue, method, datasets, metrics, limitations (escaped `|`, newlines collapsed)
- `matrix.csv`: same columns, UTF-8
- `matrix.tex`: `tabular` fragment with LaTeX-escaped cells
- `report.json`: `{"summary": {"notes", "errors", "warnings", "infos"}, "issues": [...], "entries": [...]}`
- `report.html`: self-contained comparison matrix + issues

Exit codes: `0` no WARN/ERROR, `1` at least one WARN, `2` ERROR or invalid input.

## Limitations

- Only supplied Markdown notes are parsed; no PDF/Word extraction, no online metadata lookup.
- The matrix reports what the notes say; it does not verify the papers or normalize metric names.
- Duplicate title detection normalizes case and punctuation only.
- Notes and reports may contain private research; keep them local.
