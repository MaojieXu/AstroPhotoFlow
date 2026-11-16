# Agent Note: 业务 CLI 在进程内使用完整 MCP 目录

Status: Implemented

## Problem

CLI 每次启动一个用于搜索的 MCP 子进程，工具定义不完整，标准输出和日志难以区分。生成器还把可选备注等标量当成 JSON 解析。

## Decision

生成命令按完整目录在进程内调用工具，沿用同一 HTTP 客户端与错误契约。普通标量按原类型解析，结构值支持 JSON 或 UTF-8 文件。工作区显式解析，业务 JSON 与诊断分流。CLI 和 MCP 语言复用原生 ComfyUI 的工作区设置。

## Alternatives considered

为 CLI 再维护 HTTP 路由或第二套业务参数会造成漂移；继续启动搜索视图会让已知业务命令缺少完整的工具定义。

## Consequences

离线目录不连接工作区。业务命令保留类型验证，同时去掉每次调用的启动横幅和动态工具未列出的告警。原生网页在下次加载时读取所选语言。
