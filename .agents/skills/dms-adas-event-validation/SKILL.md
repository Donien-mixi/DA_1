---
name: dms-adas-event-validation
description: >-
  Thiết kế tập dữ liệu, chia tập không rò rỉ theo người/buổi quay (subject/session-disjoint),
  làm mượt chuỗi thời gian (temporal smoothing, debouncing) và đánh giá tỷ lệ báo nhầm (FPR/giờ) ở
  mức recall cố định cho hệ thống DMS, OMS và ADAS. Dùng khi chuẩn bị dữ liệu, tinh chỉnh ngưỡng
  hoặc đánh giá độ tin cậy sự kiện.
---

# Đánh giá dữ liệu & Sự kiện cho DMS / ADAS

Trong thực tế vận hành, một hệ thống DMS/ADAS thất bại không phải vì thiếu model nhận diện mà vì **báo nhầm quá nhiều (false positive)** hoặc **số liệu đánh giá bị rò rỉ dữ liệu**.

## 1. Chống rò rỉ dữ liệu (Data Leakage Prevention)

- **DMS / OMS**: Bắt buộc chia tập `train / val / test` **theo người lái (subject-disjoint)** và **theo buổi quay (session-disjoint)**. Tuyệt đối không cắt ngẫu nhiên từng khung hình (random frame split) từ cùng một video vì cùng một khuôn mặt/ánh sáng sẽ lọt vào cả train và test, tạo accuracy ảo.
- **ADAS (làn đường, biển báo, phương tiện)**: Bắt buộc chia theo **đoạn hành trình / cung đường / ngày quay**. Tránh lấy hai frame cách nhau vài mili-giây vào hai tập khác nhau.
- **Tập hiệu chuẩn (Calibration set cho PTQ)**: Chỉ được rút từ `train`, tuyệt đối không chạm `test`.

## 2. Chuyển từ quyết định khung hình sang Logic Sự kiện (Temporal Smoothing)

Một khung hình đơn lẻ có mắt nhắm (chớp mắt tự nhiên ~150–300 ms) hoặc mất nét vạch làn 1 frame không phải một sự kiện vi phạm.

- **Đo theo thời gian thực (giây), không chỉ đếm frame**: Khi FPS trên board dao động (ví dụ 15–30 FPS), cửa sổ đếm frame bị sai lệch. Phải dùng dấu thời gian (`monotonic clock`) cho:
  - *Time-to-trigger* (ví dụ: mắt nhắm kéo dài ≥ 1.5 s mới báo buồn ngủ; lệch làn liên tục ≥ T giây mới cảnh báo).
  - *Time-to-clear / Hysteresis* để chống nhấp nháy cảnh báo liên tục.
- **Hiệu chuẩn theo từng người (Per-subject Calibration)** cho DMS: Lấy baseline EAR/MAR hoặc góc đầu trung tính trong 5–10 giây đầu lái bình thường để thích nghi với người mắt nhỏ, đeo kính hoặc vị trí gắn camera hơi lệch.

## 3. Chỉ số nghiệm thu bắt buộc

Không chỉ báo Accuracy hay mAP theo từng ảnh:

- **Mức khung hình**: mAP@50 / mIoU / Precision / Recall.
- **Mức sự kiện (Event-level)**:
  - **Event Recall** (tỷ lệ sự kiện thật bắt được).
  - **False Positive Rate theo giờ (FPR/giờ)** tại một mức Recall cố định (ví dụ: ở Event Recall = 90%, hệ thống báo nhầm bao nhiêu lần mỗi giờ lái?).
  - **Detection Latency**: Từ lúc sự kiện bắt đầu xảy ra đến lúc phát cảnh báo (ms/giây).
- **Phân tầng điều kiện môi trường**: Báo riêng kết quả cho ngày đủ sáng, ngược sáng, ban đêm/IR, và có kính (với DMS) hoặc mưa/mờ vạch (với ADAS).
