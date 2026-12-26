# Kết quả Đánh giá Định lượng & Ablation Study (Phase 4 — PC Replay)

- **Manifest:** `data\metadata\manifest_synthetic.csv` (Split đánh giá khóa: `test`, tách `subject-disjoint`)
- **Thời điểm chạy:** `2026-12-26T22:23:41`

## 1. Bảng So sánh Ablation Study (Tổng hợp)

| Cấu hình | Mô tả | Clips | Tổng phút | Event Recall (%) | Precision (%) | FPR / giờ | Latency p50 (s) | Latency p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline_frame_count` | Ngưỡng cứng + đếm frame (Baseline cũ) | 8 | 48.0 | **40.0%** | 32.0% | **42.50** | 2.17 | 2.76 |
| `fixed_monotonic` | Ngưỡng cứng + time.monotonic() | 8 | 48.0 | **95.0%** | 24.5% | **146.25** | 2.02 | 2.28 |
| `proposed_adaptive` | Auto-Calibration + Pose-Aware EAR + One-Euro + Monotonic Hysteresis (Đề xuất) | 8 | 48.0 | **100.0%** | 100.0% | **0.00** | 2.05 | 2.28 |

## 2. Phân tầng Điều kiện (Cấu hình Đề xuất `proposed_adaptive`)

| Phân tầng | Nhóm | Clips | Event Recall (%) | FPR / giờ | Latency p50 (s) |
|---|---|---:|---:|---:|---:|
| Ánh sáng | `day` | 6 | 100.0% | 0.00 | 2.05 |
| Ánh sáng | `ir_night` | 2 | 100.0% | 0.00 | 2.07 |
| Kính | `none` | 2 | 100.0% | 0.00 | 2.04 |
| Kính | `prescription` | 4 | 100.0% | 0.00 | 2.07 |
| Kính | `sunglasses` | 2 | 100.0% | 0.00 | 2.06 |
