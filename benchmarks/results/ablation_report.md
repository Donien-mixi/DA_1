# Kết quả Đánh giá Định lượng & Ablation Study (Phase 4 — PC Replay)

- **Manifest:** `data\metadata\manifest_synthetic.csv` (Split đánh giá khóa: `test`, tách `subject-disjoint`)
- **Thời điểm chạy:** `2026-12-26T20:35:01`

## 1. Bảng So sánh Ablation Study (Tổng hợp)

| Cấu hình | Mô tả | Clips | Tổng phút | Event Recall (%) | Precision (%) | FPR / giờ | Latency p50 (s) | Latency p95 (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline_frame_count` | Ngưỡng cứng + đếm frame (Baseline cũ) | 8 | 48.0 | **35.0%** | 29.2% | **42.50** | 1.92 | 2.76 |
| `fixed_monotonic` | Ngưỡng cứng + time.monotonic() | 8 | 48.0 | **95.0%** | 24.5% | **146.25** | 2.23 | 2.35 |
| `proposed_adaptive` | Auto-Calibration + Pose-Aware EAR + One-Euro + Monotonic Hysteresis (Đề xuất) | 8 | 48.0 | **100.0%** | 100.0% | **0.00** | 2.23 | 2.32 |

## 2. Phân tầng Điều kiện (Cấu hình Đề xuất `proposed_adaptive`)

| Phân tầng | Nhóm | Clips | Event Recall (%) | FPR / giờ | Latency p50 (s) |
|---|---|---:|---:|---:|---:|
| Ánh sáng | `day` | 6 | 100.0% | 0.00 | 2.23 |
| Ánh sáng | `ir_night` | 2 | 100.0% | 0.00 | 2.25 |
| Kính | `none` | 2 | 100.0% | 0.00 | 2.23 |
| Kính | `prescription` | 4 | 100.0% | 0.00 | 2.25 |
| Kính | `sunglasses` | 2 | 100.0% | 0.00 | 2.22 |
