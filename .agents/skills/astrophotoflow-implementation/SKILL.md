---
name: astrophotoflow-implementation
description: 方案已确定后使用：按仓库边界做最小正确改动，复用公开入口与原生能力，补针对性测试并报告验证结果。
---

# 最小实现

## 触发

研究或设计已完成，需要修改源码、配置或生成链时。

## 步骤

1. 读改动目录及上级 `AGENTS.md`、相关公开入口和现有测试，确认责任层与依赖方向。
2. 先写失败测试或明确复现步骤；无法自动化时记录手工复现。
3. 只改必要文件，不顺带重构、改名、格式化或升级依赖。优先复用已有函数、类型、组件和原生机制。
4. 涉及数据时保持稳定身份、成员顺序、快照、校准与原件保护；涉及失败路径时让状态可见、可安全继续。
5. 运行最小充分检查：相关 pytest、`pnpm test`、`pnpm typecheck`、`pnpm check:boundaries`；协议变更补生成物。
6. 检查 diff，确认没有混入 `.artifacts`、临时文件或无关改动。
7. 需要解释的取舍写 Agent Note；交付时区分实现、自动验证、真实运行与用户验收。

## 入口

- 后端任务：`astrophotoflow-backend`
- 前端任务：`astrophotoflow-frontend`
- 提交前：`astrophotoflow-pre-push`

## 限制

不新增未授权依赖；不在实现中顺带设计新架构；不注释失败测试；不声称未运行的检查通过。
