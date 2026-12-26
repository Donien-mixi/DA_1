---
name: uit-do-an-report-demo-prep
description: >-
  Soạn thảo báo cáo khoa học Đồ án 1 (Khoa Kỹ thuật Máy tính - UIT), tạo biểu đồ phân tích định lượng
  từ log thực nghiệm (Ablation Study, FPR/giờ vs Event Recall, FPS/Latency p50/p95, biểu đồ nhiệt độ
  Raspberry Pi 5), kiểm tra tính nhất quán số liệu và chuẩn bị kịch bản demo trực tiếp offline trên
  Raspberry Pi 5 trước GVHD/hội đồng. Dùng khi viết báo cáo, làm slide, tổng hợp kết quả thực nghiệm
  hoặc chuẩn bị buổi báo cáo/demo Đồ án 1.
---

# Soạn Báo cáo & Chuẩn bị Demo Đồ án 1 (Khoa KTMT – UIT)

## 1. Cấu trúc chuẩn Báo cáo Đồ án 1 (bám sát Đề cương đã ký)

1. **Chương 1 — Tổng quan đề tài:**
   - Bối cảnh thực tế tại Việt Nam (Luật TTATGTĐB 2024 hiệu lực 01/01/2025, đặc thù xe máy/liếc gương/kính râm/vùng lõm sóng 4G).
   - Khảo sát sản phẩm thương mại (Adsun, Navicom, Vietmap, BA GPS, Mobileye, Samsara...) và khoảng trống kỹ thuật.
   - Mục tiêu, phạm vi khóa cho Đồ án 1 (và định hướng mở rộng Đồ án 2 / KLTN), giới hạn an toàn (chỉ cảnh báo, không can thiệp vô-lăng).
2. **Chương 2 — Cơ sở lý thuyết & Công nghệ sử dụng:**
   - Kiến trúc Raspberry Pi 5 (CPU Cortex-A76), Camera NoIR + chiếu sáng hồng ngoại IR 850nm.
   - Phát hiện khuôn mặt & điểm mốc (MediaPipe Face Landmarker / PIPNet-98 ONNX).
   - Công thức **EAR / PERCLOS**, **MAR** (chú thích rõ chuẩn hóa từ "YAW" trong đề cương sơ bộ), **Head Pose (solvePnP)**, **Per-subject Auto-Calibration**, và **Temporal Filtering (`monotonic clock`)**.
3. **Chương 3 — Phân tích & Thiết kế hệ thống:**
   - Sơ đồ khối phần cứng & phần mềm (luồng capture đa luồng → inference → calibration → FSM → cảnh báo âm thanh + ghi log JSONL offline).
   - Thiết kế cấu trúc dữ liệu, cấu hình YAML và giao diện chờ ghép ADAS (`adas_context`) cho Đồ án 2.
4. **Chương 4 — Cài đặt, Thực nghiệm & Đánh giá kết quả:**
   - Quy trình thu thập dữ liệu (DMD/YawDD + tự quay người Việt, chia tập `subject-disjoint`).
   - **Bảng Ablation Study (bắt buộc):** So sánh Ngưỡng cứng đếm frame vs Ngưỡng cứng + `monotonic clock` vs Auto-Calibration + `monotonic clock` + Hysteresis trên các chỉ số `Event Recall`, `FPR/giờ`, `Detection Latency`.
   - **Bảng phân tầng điều kiện:** Ban ngày / Đêm IR 850nm / Đeo kính cận / Đeo kính râm.
   - **Bảng Benchmark phần cứng chuẩn (`edge-benchmark-protocol`):** FPS Pipeline, FPS End-to-End, Latency p50/p95, CPU %, RAM (MB), Nhiệt độ max (°C), cờ `vcgencmd get_throttled = 0x0`.
5. **Chương 5 — Kết luận & Hướng phát triển:**
   - Đánh giá mức độ hoàn thành so với 6 nội dung trong Đề cương chi tiết.
   - Hạn chế còn tồn tại (ví dụ: kính râm quá tối che hoàn toàn mắt, chưa có ngữ cảnh đường phía trước).
   - Kế hoạch chuyển tiếp sang Đồ án 2 (gắn camera thứ 2 ADAS + Context-Aware Risk Fusion) và KLTN (QAT INT8 trên AI HAT+ Hailo-8 / Jetson Orin Nano).

## 2. Quy tắc "Không số liệu trôi nổi" (Evidence Gate)

Mọi con số, bảng biểu và đồ thị đưa vào báo cáo/slide phải truy vết được trực tiếp về file thực nghiệm trong repo:
- Bảng FPS / Latency / Nhiệt độ → sinh từ script trong `scripts/analyze_benchmark.py` đọc `benchmarks/results/*.csv`.
- Bảng Event Recall / FPR/giờ → sinh từ `scripts/eval_replay.py` đọc `benchmarks/results/eval_*.json`.
- Ghi rõ ngày đo, phiên bản commit Git, kích thước input, chế độ chạy (headless/GUI) và điều kiện tản nhiệt dưới chân mỗi bảng.

## 3. Kịch bản Demo trực tiếp trên Raspberry Pi 5 (5–7 phút)

Chuẩn bị 1 lệnh khởi chạy duy nhất (`scripts/run_demo.sh`) và diễn tập đủ 4 màn:
1. **Chứng minh chạy 100% Offline:** Tắt Wi-Fi/mạng trên Pi 5 (hoặc chạy ở chế độ offline hoàn toàn), hiện trạng thái hệ thống + FPS + nhiệt độ live.
2. **Chứng minh Auto-Calibration:** Đổi giữa 2 thành viên (hoặc đeo/tháo kính), bấm nút/phím recalibrate trong 5–8 giây và cho thấy ngưỡng `EAR_thresh`, `yaw_baseline` tự cập nhật theo từng người.
3. **Chứng minh phát hiện sự kiện + chống báo nhầm:**
   - Chớp mắt nhanh & liếc ngang 1 giây → KHÔNG kêu cảnh báo.
   - Nhắm mắt ≥ 1.5s / Ngáp ≥ 2.0s / Cúi đầu ≥ 2.5s → phát âm thanh cảnh báo ngay tại chỗ và hiện log JSONL sinh ra.
4. **Chứng minh khả năng hoạt động thiếu sáng (NoIR + IR 850nm) & Video Replay:**
   - Mở video quay thực tế trong phòng tối IR 850nm chạy trực tiếp trên Pi 5 (phòng trường hợp phòng chấm đồ án quá sáng không tắt đèn được).

## 4. Phương án dự phòng ngày chấm bài (Demo Contingency)

- Luôn lưu sẵn **2 video demo dự phòng** quay màn hình thật + cảnh quay trực tiếp trên Raspberry Pi 5 (ban ngày + ban đêm IR 850nm).
- Mang sẵn dây nguồn chuẩn 5V/5A, cáp HDMI mini/micro + màn hình hoặc cấu hình sẵn hotspot/LAN trực tiếp từ laptop để SSH/VNC không phụ thuộc Wi-Fi trường.
- Khóa phiên bản chạy demo bằng Git tag (`v1.0-demo-da1`) tối thiểu 48 giờ trước buổi bảo vệ — **không sửa code lõi vào đêm trước ngày chấm**.
