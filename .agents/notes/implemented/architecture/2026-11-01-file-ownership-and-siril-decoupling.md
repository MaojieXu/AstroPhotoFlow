# Agent Note: 固定引擎并把私有集成留在 Bundle

Status: implemented

## Problem

直接把上游 ComfyUI 当普通依赖安装，会让引擎版本、前端资源和平台补丁随环境漂移；把 Siril 等私有软件塞进平台发行物又会混淆许可证与维护边界。

## Decision

仓库固定一份 ComfyUI 源码与提交，构建时压缩为 `vendor/comfyui-0.42.0.zip` 并记录来源与哈希；运行前校验后解压到 workspace 运行时。Siril 作为独立私有 Bundle，平台只保留通用 SDK、目录快照与调用边界；平台 wheel 不包含 Siril 实现。

## Alternatives considered

`pip install comfyui` 无法锁定平台补丁与前端资源；把 Siril 打进 wheel 会扩大发行物并绕过其独立分发。两者都被否决。

## Consequences

引擎升级必须重新构建 zip 并回归画布、节点、队列和执行；首次运行需要下载 CPU PyTorch 与 ComfyUI 依赖，体积明显大于 wheel；离线安装需要额外准备运行时缓存。
