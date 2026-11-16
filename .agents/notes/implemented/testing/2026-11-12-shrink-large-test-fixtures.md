# Agent Note: 按断言下限缩小大文件测试夹具

Status: implemented

## Problem

数据层测试按真实照片尺寸生成 FITS/TIFF/XISF/SER 夹具，单个用例写盘可达 23 MB，全量临时目录约 1.1 GB，Windows 上反复写入明显卡顿。

## Decision

夹具尺寸由被测断言反推，而不是沿用真实照片尺寸：显示预览上限 `DISPLAY_EDGE=1080` 只需长边 1081；Bayer 缩略图按 `stride=ceil(长边/100)` 取奇数；统计采样要求总像素大于 `STATISTICS_SAMPLES=262144`；精确尺寸断言保留原比例。新增夹具先计算最小尺寸，再决定样本。

## Alternatives considered

全局压低所有夹具会破坏分层采样和精确尺寸断言；只清理临时目录不能减少每次全量测试的写盘；把大用例标记为可选仍保留大文件。

## Consequences

单个用例写盘下降约 40% 到 96%，`tests/modules/data` 临时目录从约 1.1 GB 降到约 460 MB；两个命中尺寸下限的用例保留原断言。后续若引入尺寸预算门禁，超预算用例应直接失败。
