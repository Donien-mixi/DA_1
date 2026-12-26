# Kết quả Kiểm thử Ngáp vs Nói chuyện trên Tập Công khai thật YawDD (Mirror)

- **Số lượng clip thật:** 24 clips (gồm `Normal`, `Talking`, `Yawning`; cả Không kính, Kính cận, Kính râm)
- **Thời điểm chạy:** `2026-12-26T22:23:53`

| Cấu hình | Yawning Recall (Clip) | Talking False Positive Rate | Normal False Positive Rate | Tổng FP trên clip không ngáp |
|---|---:|---:|---:|---:|
| `fixed_monotonic` | **62.5%** (5/8) | **0.0%** (0/8) | 0.0% (0/8) | 0 |
| `proposed_adaptive` | **75.0%** (6/8) | **0.0%** (0/8) | 0.0% (0/8) | 0 |
