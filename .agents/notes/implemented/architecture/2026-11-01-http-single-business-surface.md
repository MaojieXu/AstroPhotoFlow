# Agent Note: HTTP 是唯一业务表面

Status: implemented

## Problem

HTTP、CLI 和 MCP 各自实现业务逻辑会产生参数、错误和权限漂移，也会让接口层绕过模块边界直接写数据库。

## Decision

FastAPI 的 `/api/v1` 是唯一业务表面；CLI 与 MCP 通过 `AssetClient` 调用 HTTP，不直接访问 SQLite、不复制领域规则。CLI 为减少进程开销在进程内构建 FastMCP catalog，再通过 Client 调工具，底层仍是 HTTP。ComfyUI 页面经 `/astrophotoflow/api/v1` 同源代理访问领域服务。

## Alternatives considered

让 MCP 直接打开数据库会绕过服务层的锁、认证和事务；为每个入口单独实现业务会形成第二套实现。两者都被否决。

## Consequences

CLI 和默认 MCP 都要求工作台已运行；`apf mcp --auto-start` 是明确的启动例外。接口层的工具数量与 HTTP 操作数量不必一一对应，生成物必须与实现一起核对。
