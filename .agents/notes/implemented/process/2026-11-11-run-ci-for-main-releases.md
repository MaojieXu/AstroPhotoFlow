# Agent Note: 自动 CI 只覆盖 main 发布流程

Status: implemented

## Problem

日常开发在本地运行适用检查；每次推送 `dev` 都启动完整 GitHub Actions 会重复消耗时间和额度。

## Decision

CI 的 `pull_request` 与 `push` 触发分支都限定为 `main`。发布 PR 继续在 Windows 与 Ubuntu 上运行文档、构建、测试、wheel/sdist 与发行校验；日常 `dev` 依赖本地检查回执。

## Alternatives considered

保留 `dev` 全量 CI 会重复本地验证；完全关闭 CI 会失去干净环境中的发布前验证。当前选择只保留发布门禁。

## Consequences

`dev` 的变更在本地合并前必须显式运行适用检查；发布 PR 是跨平台与打包问题的最后防线；不能把“CI 没跑”解释为“检查通过”。
