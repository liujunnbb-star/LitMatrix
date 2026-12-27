---
name: lit-matrix
description: "Turn Markdown paper notes into a literature comparison matrix (key, year, venue, method, datasets, metrics, limitations), audit missing or duplicate fields, and export Markdown, CSV, LaTeX, and HTML/JSON reports. Use for 文献对比矩阵、论文笔记整理、相关工作表格、多篇论文对比、literature matrix, paper comparison table or related-work matrix."
---

# LitMatrix

Compare papers side by side from structured Markdown notes instead of re-reading them.

1. Collect the authoritative paper notes. Each note is a `.md` file with YAML-like frontmatter (`---` block) or bullet `key: value` metadata. Required: `title`, `year`, `method`, `datasets`, `metrics`; recommended: `venue`, `limitations`, `url`. `key` defaults to the filename. Lists may be `[A, B]` or `A, B` / `A，B` / `A; B`.
2. Scan for missing or duplicate entries:

   ```sh
   python "<skill>/scripts/lit_matrix.py" scan "<notes-dir>"
   ```

3. Audit and generate all outputs:

   ```sh
   python "<skill>/scripts/lit_matrix.py" audit "<notes-dir>" --out "<report-dir>"
   ```

   Outputs: `matrix.md`, `matrix.csv`, `matrix.tex`, `report.json`, `report.html`.
   Exit codes: `0` no WARN/ERROR, `1` at least one WARN, `2` ERROR (duplicate key, missing title) or invalid input.
4. Triage ERROR first (`DUPLICATE_KEY`, `MISSING_TITLE`), then WARN (`MISSING_FIELD`, `MISSING_LIMITATIONS`, `DUPLICATE_TITLE`, `INVALID_YEAR`). Do not invent missing metadata; read the paper or ask the user. Verify duplicate titles and years against the actual papers.
5. For a quick table without files: `python "<skill>/scripts/lit_matrix.py" matrix "<notes-dir>" --format markdown|csv|latex`.
6. Report notes count, errors/warnings, which notes are incomplete, and the export paths. Remind the user that the matrix is only as accurate as the notes; keep private notes/reports local.

See [the notes format](references/notes-format.md).
