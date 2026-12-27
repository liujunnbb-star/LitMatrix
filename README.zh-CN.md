# LitMatrix · 文献对比矩阵

十几篇论文笔记散落在不同文件里，方法、数据集、指标、局限各不相同，写相关工作时还要一篇篇翻？

LitMatrix 是一个智能体 Skill 加离线 Python 工具：把结构化的 Markdown 论文笔记整理成对比矩阵（key、年份、会议、方法、数据集、指标、局限），检查缺失/重复字段，并导出 Markdown、CSV、LaTeX 和 HTML/JSON 报告。

## 一分钟体验

在项目根目录用 Python 3.9 或更高版本执行，无需第三方依赖。

```sh
python skills/lit-matrix/scripts/lit_matrix.py scan demo/notes
python skills/lit-matrix/scripts/lit_matrix.py audit demo/notes --out demo/preview
```

打开 `demo/preview/matrix.md` 或 `demo/preview/report.html`。合成示例包含 4 篇笔记：一处重复标题、两篇缺局限性、一篇缺指标。检查结果为 **0 个 ERROR、4 个 WARN**，退出码为 1。

## 功能

| 命令 | 输出 |
|---|---|
| `scan <笔记目录>` | 笔记数量与问题 |
| `matrix <笔记目录> --format markdown\|csv\|latex` | 在终端输出矩阵 |
| `audit <笔记目录> --out <目录>` | `matrix.md`、`matrix.csv`、`matrix.tex`、`report.json`、`report.html` |

检查项：`DUPLICATE_KEY`、`MISSING_TITLE`、`MISSING_FIELD`、`MISSING_LIMITATIONS`、`DUPLICATE_TITLE`、`INVALID_YEAR`。格式说明见 [笔记格式](skills/lit-matrix/references/notes-format.md)。

## 让智能体使用

把 `skills/lit-matrix` 复制到 `$CODEX_HOME/skills`、`~/.codex/skills` 或 `.claude/skills`。然后：

> 用 $lit-matrix 对比这些论文笔记，列出缺失字段和重复标题，并导出 Markdown/LaTeX 矩阵。不要编造元数据。

## 范围与限制

- 离线、只用 Python 标准库、不联网；只读取 Markdown 笔记。
- 矩阵准确性取决于笔记本身；不做 PDF 提取、不联网查元数据、不统一指标名称。
- 报告含笔记元数据，私有笔记/报告请留在本地。

## 许可证

MIT。示例数据全部为合成数据，不包含任何私有信息。
