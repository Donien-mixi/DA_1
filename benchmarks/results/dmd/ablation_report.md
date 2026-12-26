# Kết quả Đánh giá Định lượng & Ablation Study (Phase 4 — PC Replay)

- **Manifest:** `data\metadata\manifest_dmd.csv` (Split đánh giá khóa: `test`, tách `subject-disjoint`)
- **Thời điểm chạy:** `2026-12-26T22:23:47`

## 1. Bảng So sánh Ablation Study (Tổng hợp)

| Cấu hình | Mô tả | Clips | Tổng phút | Event Recall (%) | Precision (%) | FPR / giờ | Latency p50 (s) | Latency p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline_frame_count` | Ngưỡng cứng + đếm frame (Baseline cũ) | 12 | 37.3 | **22.6%** | 91.3% | **3.21** | 2.69 | 4.77 |
| `fixed_monotonic` | Ngưỡng cứng + time.monotonic() | 12 | 37.3 | **80.7%** | 69.4% | **53.05** | 1.38 | 3.77 |
| `proposed_adaptive` | Auto-Calibration + Pose-Aware EAR + One-Euro + Monotonic Hysteresis (Đề xuất) | 12 | 37.3 | **85.0%** | 70.5% | **53.05** | 1.55 | 3.10 |

## 2. Phân tầng Điều kiện (Cấu hình Đề xuất `proposed_adaptive`)

| Phân tầng | Nhóm | Clips | Event Recall (%) | FPR / giờ | Latency p50 (s) |
|---|---|---:|---:|---:|---:|
| Ánh sáng | `day` | 12 | 85.0% | 53.05 | 1.55 |
| Kính | `prescription` | 12 | 85.0% | 53.05 | 1.55 |
