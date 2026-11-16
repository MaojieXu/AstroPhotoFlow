# Agent Note: 不用 npm 统一安装整个 Python 工作台

Status: rejected — 会让 npm 承担 3.6 GB Python 运行时的下载、校验与升级，收益低于维护成本。

## Problem

希望用户只装 Node，通过 `npx` 或 npm 包一次获得 MCP、CLI、前端与 ComfyUI 运行时，避免分别管理 Python 与 Node。

## Proposal

做一个 npm 包，在安装或首次运行时下载 wheel、托管 Python、CPU PyTorch 与 ComfyUI 运行时，并代理 `apf`、`apf-service` 和 MCP 启动。

## Alternatives considered

保留 Python wheel 作为工作台安装物，npm 只分发不含业务逻辑的 MCP 适配器；或让 npm 仅打印安装指引，不实际管理 Python。当前选择前者：Node 只负责 Agent 入口，Python 工作台仍由 uv/wheel 安装。

## Consequences

npm 包不需要处理 Python ABI、Windows 进程树、PyTorch 索引、运行时校验与卸载；用户仍需安装 Python 运行时。若未来出现真正的单文件 Python 打包方案，再重新评估。
