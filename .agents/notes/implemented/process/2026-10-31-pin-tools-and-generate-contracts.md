# Agent Note: 固定工具版本与接口生成链

Status: implemented

## Problem

Python、前端和 Agent 入口跨越多套工具，手抄 OpenAPI、MCP 工具和前端 SDK 会持续漂移。

## Decision

固定关键工具版本：Python 3.12.15、uv 0.13.5、Node 26.8.2、pnpm 11.13.1；以 OpenAPI 快照为契约源，`pnpm docs:api` 导出接口，`pnpm generate:sdk` 生成前端客户端，MCP 工具与 CLI 从同一注册表生成。锁文件提交到仓库，生成物与源码一起评审。

## Alternatives considered

不固定版本会让不同机器解析出不同依赖；手写三套客户端无法保证参数和错误一致。两者都被否决。

## Consequences

升级工具或改接口后必须重新生成并检查 diff；生成物没有漂移门禁时，评审要显式核对；新增入口优先复用生成链，不手写协议。
