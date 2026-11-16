# Agent Note: 按断言下限缩小大文件测试夹具

Status: Implemented

## Problem

数据层测试为验证预览缩放和统计采样，按真实照片尺寸生成 FITS/TIFF/XISF/SER 夹具。单个用例写盘可达 23 MB，全量测试临时目录累计约 1.1 GB；Windows 上大文件反复写入会让机器明显卡顿。

## Decision

夹具尺寸由被测断言反推，而不是沿用真实照片尺寸：

- display 预览上限是 `DISPLAY_EDGE = 1080`，证明缩放只需长边 1081。
- Bayer 缩略图断言 `(96, 48)` 由 `stride = ceil(长边 / 100)` 取奇数推出；240×480 与 1200×2400 得到同一结果。
- 统计采样断言 `rows < height` 或 `np.unique(np.diff(rows)).size > 1` 时，总像素必须大于 `STATISTICS_SAMPLES = 262144`，这是硬下限。
- 精确输出尺寸（如 `(150, 200)`、`(1080, 810)`）优先保留；`test_high_depth_thumbnail_maps_only_preview_sized_pixels` 因此用 900×1200 保持 4:3 比例，而不是改成 1081×1081。
- `test_native_siril_cancel` 只验证取消与原件不变，用 1024×1024 即可。

本次改动覆盖 `test_fits_preview.py` 的两个用例、`test_import_pipeline.py::test_high_depth_thumbnail_maps_only_preview_sized_pixels`、`test_display_previews.py::test_display_is_lazy_sized_cached_and_keeps_thumbnail` 和可选的 `test_native_siril_cancel.py`。

## Alternatives considered

全局压低所有夹具尺寸会破坏分层采样和精确尺寸断言；只清理临时目录不解决问题，因为每次全量测试都会重新生成同样大的文件。把大用例标记为可选仍需保留大文件，不能降低日常运行的写盘量。

## Consequences

单个用例写盘下降约 40% 到 96%，`tests/modules/data` 全量临时目录从约 1.1 GB 降到约 460 MB，两个正好命中尺寸下限的用例保持原断言。后续新增夹具应先用同样方法从断言推出最小尺寸；引入尺寸预算门禁后，超出预算的用例会直接失败。
