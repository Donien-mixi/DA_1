---
name: dms-core-pipeline-calibration
description: >-
  Thiết kế, lập trình và tinh chỉnh lõi hệ thống giám sát tài xế DMS chạy hoàn toàn offline trên
  CPU Raspberry Pi 5: nhận diện face landmark (MediaPipe Face Landmarker / ONNX Runtime / PIPNet-98),
  tính EAR/PERCLOS, MAR (ngáp), Head Pose (Pitch/Yaw/Roll qua solvePnP), tự hiệu chuẩn theo từng
  tài xế (per-subject auto-calibration), bộ lọc trạng thái theo thời gian thực (time.monotonic FSM)
  và hợp đồng ghi log sự kiện sẵn sàng mở rộng sang ADAS (Đồ án 2). Dùng khi thiết kế kiến trúc,
  viết code lõi DMS, chỉnh ngưỡng hoặc debug nhận diện mắt/miệng/hướng đầu.
---

# Kiến trúc & Lập trình Lõi DMS Offline trên Raspberry Pi 5 CPU

## 1. Lưu ý thuật ngữ bắt buộc (tránh nhầm lẫn giữa báo cáo & code)

Trong *Phiếu đăng ký Đồ án 1*, mục tiêu ghi *"ngáp dựa trên thông số YAW"* — đây là cách viết rút gọn dễ nhầm với góc quay đầu **Yaw**. Trong toàn bộ code, cấu hình và báo cáo kỹ thuật, **bắt buộc chuẩn hóa**:
- **Nhắm mắt kéo dài (Drowsiness / Eye Closure):** `EAR` (*Eye Aspect Ratio*) và `PERCLOS` (*Percentage of Eye Closure*).
- **Ngáp (Yawning):** `MAR` (*Mouth Aspect Ratio*).
- **Quay / cúi đầu mất tập trung (Distraction / Head Pose):** `Yaw` (quay trái/phải), `Pitch` (cúi/ngẩng), `Roll` (nghiêng đầu).

## 2. Lựa chọn & Tối ưu Engine Suy luận trên CPU Raspberry Pi 5

Raspberry Pi 5 (Cortex-A76, 4 nhân, 4GB RAM) có thể chạy real-time (15–30 FPS) nếu chọn đúng pipeline nhẹ:
- **Lựa chọn ưu tiên 1 (Baseline nhanh & ổn định):** `MediaPipe Face Landmarker` (TFLite CPU, 468/478 landmarks, có hỗ trợ iris/blendshapes, dễ triển khai offline bằng file `.task` cục bộ).
- **Lựa chọn ưu tiên 2 (Đối chứng / Mở rộng QAT ở KLTN):** Detector mặt nhẹ (UltraFace / YuNet / SCRFD ONNX) + Landmark model **PIPNet-98** (chạy qua `onnxruntime` CPU với `intra_op_num_threads=2..4`).
- **Tách interface detector/landmarker (`BaseFaceAnalyzer`):** Toàn bộ code tính EAR/MAR/Head Pose/Calibration/FSM phải đọc chung một cấu trúc `FaceMetrics` chuẩn hóa, giúp đổi backend từ MediaPipe ↔ PIPNet-98 ONNX trong 1 dòng config để so sánh benchmark công bằng.

## 3. Công thức hình học lõi

### 3.1. EAR (Eye Aspect Ratio)
Với 6 điểm quanh mỗi mắt $(p_1, p_2, p_3, p_4, p_5, p_6)$:
$$\text{EAR} = \frac{\|p_2 - p_6\| + \|p_3 - p_5\|}{2 \cdot \|p_1 - p_4\|}$$
- Tính riêng `ear_left`, `ear_right` và lấy `ear = (ear_left + ear_right) / 2.0` (khi đầu quay góc vừa phải có thể dùng trọng số hoặc `max(ear_left, ear_right)` để tránh báo nhầm do che khuất 1 mắt).

### 3.2. MAR (Mouth Aspect Ratio)
Với các cặp điểm môi trong theo chiều dọc và chiều ngang khóe miệng:
$$\text{MAR} = \frac{\|m_{\text{top1}} - m_{\text{bot1}}\| + \|m_{\text{top2}} - m_{\text{bot2}}\| + \|m_{\text{top3}} - m_{\text{bot3}}\|}{3 \cdot \|m_{\text{left}} - m_{\text{right}}\|}$$
- Kết hợp kiểm tra thời lượng mở miệng liên tục (thường ≥ 1.8–2.5 giây) để phân biệt **ngáp thật** với **nói chuyện / cười**.

### 3.3. Head Pose (Pitch / Yaw / Roll)
- Dùng `cv2.solvePnP` (6 điểm mốc chuẩn: đầu mũi, cằm, khóe mắt trái/phải, khóe miệng trái/phải) với ma trận nội tại camera xấp xỉ từ `(width, height)` hoặc file hiệu chuẩn camera thật.
- Chuyển `rvec` → ma trận xoay `cv2.Rodrigues` → góc Euler `(pitch, yaw, roll)` theo độ (°), làm mượt bằng **EMA (Exponential Moving Average)** hoặc **One-Euro Filter** để triệt rung lắc cabin.

## 4. Tự hiệu chuẩn theo từng tài xế (Per-Subject Auto-Calibration)

Thay vì dùng ngưỡng cứng (`EAR < 0.22`), hệ thống chạy pha `CALIBRATING` ngay khi khởi động:
1. **Thu thập mẫu hợp lệ trong $T_{\text{cal}} = 5\text{–}10\text{ giây}$** (chỉ lấy các frame phát hiện được mặt ổn định, không nhắm mắt quá lâu, góc đầu gần nhìn thẳng).
2. **Loại nhiễu (Outlier Rejection):** Không dùng trung bình thô (dễ lệch do chớp mắt). Dùng **Median + MAD** (hoặc loại 15% giá trị thấp nhất của EAR để bỏ chớp mắt tự nhiên) để tính:
   - `ear_baseline`, `mar_baseline`, `yaw_baseline`, `pitch_baseline`.
3. **Tính ngưỡng thích ứng (Relative Thresholds):**
   - `ear_thresh = clamp(ear_baseline * k_ear, min_ear, max_ear)` (ví dụ $k_{\text{ear}} \approx 0.72\text{–}0.78$).
   - `mar_thresh = max(mar_baseline + delta_mar, min_mar)`.
   - `yaw_delta = yaw - yaw_baseline`, `pitch_delta = pitch - pitch_baseline` → thích nghi tự động khi gắn camera hơi lệch trục hoặc tài xế ngồi ghế cao/thấp khác nhau.
4. **Cơ chế an toàn khi mất calibration / đeo kính râm tối:** Nếu sau timeout (ví dụ 15 giây) không đủ mẫu hợp lệ, fallback về bộ ngưỡng mặc định an toàn trong YAML và ghi cờ `calibration_mode: "fallback"` vào log.

## 5. Bộ lọc Sự kiện Thời gian thực (Monotonic FSM)

**Quy tắc tuyệt đối:** Mọi bộ đếm thời lượng sự kiện đều dùng `time.monotonic()`, **không bao giờ** đếm theo số frame.

- **Các trạng thái chuẩn:** `INIT` → `CALIBRATING` → `NORMAL` → `WARNING_CANDIDATE` → `ALERT_ACTIVE` → `COOLDOWN`.
- **Hysteresis (2 ngưỡng vào/ra):**
  - Bắt đầu đếm nhắm mắt khi `ear < ear_enter_thresh`, nhưng chỉ reset khi `ear > ear_exit_thresh` (tránh nhấp nháy quanh biên).
  - Xử lý mất mặt ngắn hạn (`face_lost < 0.5s`): giữ trạng thái trước đó (grace period), không reset bộ đếm đột ngột. Nếu mất mặt kéo dài (ví dụ ≥ 3.0s), phát cảnh báo trạng thái `FACE_OCCLUDED_OR_LOST` riêng (không gán nhầm thành buồn ngủ).
- **Ví dụ ngưỡng khởi điểm (tinh chỉnh lại bằng tập validation, không chạm test):**
  - Nhắm mắt kéo dài (`DROWSY_EYE`): duy trì ≥ 1.5s.
  - Ngáp (`YAWN`): duy trì ≥ 2.0s.
  - Mất tập trung quay/cúi đầu (`DISTRACTION_HEAD`): `|yaw_delta| > 28°` hoặc `pitch_delta < -20°` duy trì ≥ 2.0–2.5s.

## 6. Hợp đồng Log Sự kiện Offline (Sẵn sàng ghép ADAS ở Đồ án 2)

Ghi mọi sự kiện ra file JSONL cục bộ (`logs/events_YYYYMMDD_HHMMSS.jsonl`), **không** lưu ảnh/video mặt thô mặc định:

```json
{
  "schema_version": "1.0",
  "session_id": "20270315_142000_rpi5",
  "timestamp_iso": "2027-03-15T14:21:05.312+07:00",
  "monotonic_sec": 65.312,
  "event_type": "DROWSY_EYE",
  "severity": "HIGH",
  "duration_sec": 1.62,
  "metrics": {
    "ear": 0.16,
    "ear_baseline": 0.29,
    "mar": 0.21,
    "yaw_delta_deg": 4.2,
    "pitch_delta_deg": -5.1,
    "perclos_60s": 0.24
  },
  "calibration_mode": "auto",
  "adas_context": null
}
```

Trường `adas_context: null` là điểm nối chuẩn để Đồ án 2 ghép trạng thái làn đường / TTC phía trước mà không phá vỡ định dạng log của Đồ án 1.
