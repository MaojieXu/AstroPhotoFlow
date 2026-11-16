# Agent Note: 共享模块契约与隔离工作空间

Status: implemented

## Problem

并行开发与多个工作空间共享进程、端口和数据库，容易让模块互相读私有 ORM，也让验证状态互相污染。

## Decision

以 `contracts`、`core`、`data`、`software`、`nodes`、`interfaces` 分层；跨模块只通过公开入口合作，数据模块以 `modules/data/public.py` 为边界，`contracts` 只依赖标准库与 Pydantic，`core` 不依赖业务，`interfaces` 不直接写 SQLite。每个 workspace 拥有独立配置、数据库、素材目录、预览和运行记录。

## Alternatives considered

共享一个全局数据库会让 workspace 之间难以隔离；每个模块独立服务会引入不必要的网络与部署成本。当前选择是模块化单体加文件级 workspace 隔离。

## Consequences

`tests/architecture/test_import_boundaries.py` 持续检查边界；显式迁移元数据是 `core` 的已知例外；新增跨模块能力先找公开入口，不新增第二套模型或私有导入。
