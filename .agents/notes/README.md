# Agent Notes

Agent Note 记录代码与文档无法承载的长期决定：为什么这样做、放弃了什么、付出了什么代价。这里不是任务清单、设计全文或历史归档。

## 目录与状态

- `proposed/<class>/`：尚未实施、仍值得评审的方案。
- `implemented/<class>/`：已经交付的决定；随实际代码更新路径、名称与默认值，但不改写原决定。
- `rejected/<class>/`：明确否决、且理由能阻止重复犯错的方案。
- `archived/legacy-<date>/`：冻结的历史快照，只用于追溯，不是当前事实。

`class` 取 `feature`、`bug-fix`、`simplification`、`architecture`、`process`、`testing`。文件名是首次提出日期加主题：`YYYY-MM-DD-topic-title.md`。禁止 `INDEX.md`；活动笔记就是索引。

## 何时写

只在决定具有长期维护价值时写：模块边界、数据与状态归属、不可逆的取舍、失败语义、安全规则、发布或验证流程。普通修复、局部 UI 调整、机械重命名不写。一个决定只由一个活动笔记拥有；被取代时新建笔记并链接旧笔记，不把旧笔记改成相反结论。

写之前先搜索活动树与历史归档，确认没有重复；旧笔记只能作为线索，事实必须回到当前源码、测试和文档验证。

## 格式

实现：

```markdown
# Agent Note: 标题

Status: implemented

## Problem

## Decision

## Alternatives considered

## Consequences
```

提议使用 `Status: proposed`，正文为 `Problem`、`Proposal`、`Alternatives considered`、`Acceptance criteria`、`Risks`。否决使用 `Status: rejected — 一句话理由`，保留 `Problem`、`Proposal`、`Alternatives considered`。`Alternatives considered` 必须写真实备选及失败原因；没有记录就写“未比较”，不编造。

已实现笔记只写已经发生的事实，禁止 `Proposal`、`Plan`、`Acceptance criteria`。提议笔记可以写将来时。

## 归档

旧活动笔记全部冻结在 `archived/legacy-2026-11-12/`，清单是 `MANIFEST.json`，含原路径、原状态、SHA-256。归档文件不得编辑、移动、翻译或删除。新的历史快照使用 `archived/legacy-<date>/<class>/`，保留原路径与校验清单；不要改写旧文件来适配新格式。

## 验证

`pnpm check:docs` 校验目录、命名、状态、必需章节、重复活动笔记、归档清单与校验值。写完后运行它；涉及代码时另按 [测试文档](../../docs/testing.md) 运行针对性测试。
