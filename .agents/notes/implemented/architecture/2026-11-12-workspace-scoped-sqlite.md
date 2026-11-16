# Agent Note: 每个工作空间使用独立 SQLite

Status: implemented

## Problem

多个 workspace 共享数据库会让素材、任务和运行状态互相污染；纯文件存储又无法支持可查询的业务事实与并发锁。

## Decision

每个 workspace 使用自己的 SQLite 数据库。连接启用外键、WAL 和 `busy_timeout=5000`；读事务显式 `BEGIN` 固定快照，写事务使用 `BEGIN IMMEDIATE`；`apf-service serve` 持有 `.database.lock` 作为单写者，跨进程控制另用 `run/control.lock`。预发布阶段以 `0001_current_library` 为基线，正式版本才引入连续迁移。

## Alternatives considered

全局数据库无法隔离 workspace；每个模块独立数据库会制造跨库事务和一致性问题。当前选择单库加单写者。

## Consequences

备份与迁移按 workspace 进行；服务未启动时 CLI 不能写库；开发期 schema 变更可能需要重建 workspace，不能让旧库静默升级。
