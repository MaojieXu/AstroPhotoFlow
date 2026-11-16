# Agent Note: 固定开发解释器并实际探测运行时

Status: implemented

## Problem

开发环境曾同时使用系统 Python 与 uv 托管 Python；托管目录改名后旧 venv 的 trampoline 指向不存在的路径，而复用判定只看指纹和文件存在，坏环境直到启动才以“ComfyUI 启动失败”暴露。

## Decision

`scripts/bootstrap.ps1` 固定 `uv python install --no-registry 3.12.15`，用 `uv python find 3.12.15` 取得托管解释器；已有开发 venv 指向其他解释器时重建。`core/workbench/runtime.py` 的复用要求指纹、标记和 `probe_python()` 的 `import torch` 结果同时成立；探测失败则重建。端口只写入 `run/processes.json` 的 `actual_ports`，不回写 `config.toml`。`apf env doctor` 检查解释器、uv/node/pnpm、runtime 与默认 workspace。

## Alternatives considered

继续系统 Python 优先无法复现环境；只比较时间戳或 `pyvenv.cfg` 不能证明 DLL 可用；启动回写配置会让配置与最近一次运行互相覆盖。三者都被否决。

## Consequences

升级后首次准备可能重建开发 venv 与 ComfyUI runtime；`config.toml` 不再随启动变化；doctor 的 runtime 指纹比较忽略 uv 版本，因为不同 uv 可以运行同一份固定 runtime。
