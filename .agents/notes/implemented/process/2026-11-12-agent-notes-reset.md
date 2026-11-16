# Agent Note: 重建轻量 Agent Notes 与开发工作流

Status: implemented

## Problem

旧 Notes 只有 `implemented/`，196 条记录混合了仍在生效的决定、已过时的计划和无法核实的推断；旧流程也没有明确要求先检索现有实现与官方文档，容易重复建设。

## Decision

把全部旧 Notes 冻结到 `archived/legacy-2026-11-12/`，保留原路径、状态与 SHA-256 清单，只用于追溯。活动树改为 `proposed/`、`implemented/`、`rejected/` 三类，按 feature、bug-fix、simplification、architecture、process、testing 分类；实现笔记保留四节，提议笔记增加验收标准与风险，拒绝笔记保留理由。开发流程采用 `Inspect → Research → Reuse → Plan → Implement → Verify → Document`：先查仓库、架构、标准库、已装依赖与官方文档，再决定复用还是新增；简单修复允许跳过设计文档。新增 `research-first` 与 `implementation` Skill，复用既有 note/pre-push 等 Skill 承载记录与验证。

## Alternatives considered

直接保留旧 Notes 会继续把历史计划当作现状；照搬 DeepSeek 的双语 triplet、sidecar 哈希与归档 manifest 对单 Maintainer 项目过重；把每条旧笔记改写成新格式会制造大量低价值文件。

## Consequences

旧 Notes 不再作为权威事实；新笔记数量会明显少于旧体系，只有长期决策才记录；`pnpm check:docs` 校验目录、状态、章节、重复活动笔记和归档完整性；历史设计若仍有效，必须用当前源码和测试重新证明后再写入。
