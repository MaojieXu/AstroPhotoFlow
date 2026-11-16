# Agent Note: 工作区选择与 CLI 可观测性

Status: proposed

## Problem

业务命令选择 workspace 主要依赖 `ASTROPHOTOFLOW_CONFIG`，容易误用 `APF_WORKSPACE` 或默认 workspace；`list-tools` 只显示动态搜索入口；长任务缺少有界等待和按原因聚合的错误。

## Proposal

让所有业务命令支持显式 `--workspace`，并在输出中显示实际目标；提供可发现的完整工具目录与参数说明；把业务 JSON 与日志、横幅分离，保证 Windows UTF-8 和安静输出；长任务提供有界等待、批次进度、原件可用数量和按根因聚合的错误；`status`/`stop` 区分本工作区进程与占用同端口的其他进程。

## Alternatives considered

继续依赖环境变量会让多 workspace 切换不可见；为每次长任务无限轮询会放大 token 与日志；把诊断信息混入 stdout 会破坏机器可读输出。

## Acceptance criteria

- 每个业务命令都能显式指定 workspace，并回显实际目标。
- 帮助能列出具体工具与参数，而不是只给 `call-tool`。
- stdout 只含业务结果，日志与启动横幅走 stderr；Windows 控制台编码不影响退出码。
- 长任务等待有上限，返回进度、可用数量和聚合错误。
- `status` 能列出本工作区进程及端口占用者。

## Risks

统一输出契约会触及大量命令；workspace 解析顺序若改变可能影响现有脚本；端口归属判断在权限不足时可能不完整。
