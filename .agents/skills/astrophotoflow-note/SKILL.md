---
name: astrophotoflow-note
description: 管理本仓库 Agent Notes：在非显然的决定、修复或简化后，按 proposed/implemented/rejected 记录问题、决定、备选方案与后果；也用于归档与追溯历史决定。
---

# 写 Agent Note

## 触发

完成一次需要解释的取舍、修复或流程变更后；或需要追溯某个决定的原因时。

## 步骤

1. 判断是否值得写：选择了方案并放弃了其他候选、承担了已知代价、修了需要解释根因的缺陷、改变了流程或门禁。计划与待办只在确有评审价值时写 `proposed/`。
2. 选状态与 class：`proposed`、`implemented`、`rejected`；class 取 `feature`、`bug-fix`、`simplification`、`architecture`、`process`、`testing`。
3. 新建 `.agents/notes/<status>/<class>/YYYY-MM-DD-<slug>.md`，日期用决定日期，slug 用小写短横线英文。
4. 使用固定头与章节：第一行 `# Agent Note: <标题>`，空行，`Status: implemented` / `Status: proposed` / `Status: rejected — 理由`。implemented 写 `Problem`、`Decision`、`Alternatives considered`、`Consequences`；proposed 写 `Problem`、`Proposal`、`Alternatives considered`、`Acceptance criteria`、`Risks`；rejected 写 `Problem`、`Proposal`、`Alternatives considered`。
5. `Alternatives considered` 写真实备选与失败原因；没有比较就写未比较，不编造。被取代时新建笔记并链接旧笔记。
6. 归档旧笔记时保留原路径与校验值，更新 `MANIFEST.json`；归档文件冻结。
7. 跑 `python scripts/verify_docs.py notes`。

## 入口

- 规则：`.agents/notes/README.md`
- 校验：`python scripts/verify_docs.py notes`
