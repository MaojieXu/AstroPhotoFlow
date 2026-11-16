# Agent Note: 以单一控制入口管理双服务生命周期

Status: implemented

## Problem

启动、停止和重启要处理端口占用、并发操作、进程崩溃和未知结果；如果没有单一控制点，状态会分散在配置、回执和进程表里。

## Decision

每个 workspace 运行两个常驻进程：ComfyUI 网页与引擎、FastAPI 领域服务。`apf` 是短进程控制器，通过 core 的锁与文件回执串行执行 `init`、`start`、`stop`、`restart`；实际端口写入 `run/processes.json`，`config.toml` 只保存首选值和配置。启动前检查已有进程和 maintenance 状态，停止时先排空服务再终止进程树。

## Alternatives considered

引入第三个常驻 supervisor 会增加常驻进程和故障面；把两个服务合并为一个进程会失去引擎崩溃隔离。当前保留两个进程和一个按需控制器。

## Consequences

`apf start` 结束后控制器退出，崩溃不会自动重启，下一次 `status`/`start` 才暴露；控制器必须持续校验进程身份与 workspace，避免停止别人的进程。运行时就绪与端口采用实际回执，不回写用户配置。
