# LitMatrix

**Ten papers, ten note files, and no idea which one used which dataset?**

LitMatrix is an agent skill and offline Python tool that turns structured Markdown paper notes into a comparison matrix (key, year, venue, method, datasets, metrics, limitations), audits missing/duplicate metadata, and exports Markdown, CSV, LaTeX, and an interactive HTML/JSON report.

## Try it locally

Run from the repository root with Python 3.9+. No third-party packages are required.

```sh
python skills/lit-matrix/scripts/lit_matrix.py scan demo/notes
python skills/lit-matrix/scripts/lit_matrix.py audit demo/notes --out demo/preview
```

Open `demo/preview/matrix.md` or `demo/preview/report.html`. The synthetic demo has 4 notes: one duplicate title, two missing limitations, and one missing metrics field. The audit reports **0 ERROR, 4 WARN** and exits with code 1.

## What it does

| Command | Output |
|---|---|
| `scan <notes-dir>` | Note count and issues |
| `matrix <notes-dir> --format markdown\|csv\|latex` | Matrix on stdout |
| `audit <notes-dir> --out <dir>` | `matrix.md`, `matrix.csv`, `matrix.tex`, `report.json`, `report.html` |

Checks: `DUPLICATE_KEY`, `MISSING_TITLE`, `MISSING_FIELD`, `MISSING_LIMITATIONS`, `DUPLICATE_TITLE`, `INVALID_YEAR`. See [the notes format](skills/lit-matrix/references/notes-format.md).

## Use with an agent

Copy `skills/lit-matrix` into `$CODEX_HOME/skills`, `~/.codex/skills`, or `.claude/skills`. Then:

> Use $lit-matrix to compare my paper notes, list missing fields and duplicate titles, and export a Markdown/LaTeX matrix. Do not invent metadata.

## Scope and limitations

- Offline, Python standard library only, no network; reads Markdown notes only.
- Matrix accuracy equals note accuracy; no PDF extraction, no online lookup, no metric normalization.
- Reports contain note metadata; keep private notes/reports local.

## License

MIT. The demo is synthetic and contains no private data.
