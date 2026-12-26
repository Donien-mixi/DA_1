---
name: edge-quantization-qat-ptq
description: >-
  Quy trình lượng tử hóa và biên dịch mô hình học sâu cho thiết bị biên (PTQ, QAT, PyTorch → ONNX →
  Hailo HEF / TensorRT / TFLite), kiểm tra parity FP32 vs INT8 và đánh giá công bằng ΔmAP/ΔmIoU.
  Dùng khi nén mô hình YOLO/phân đoạn cho ADAS/DMS hoặc triển khai lên AI HAT+ (Hailo-8/8L), Jetson, Pi 5.
---

# Lượng tử hóa & Biên dịch Edge (PTQ / QAT → HEF / TensorRT)

Nguyên tắc: **Biên dịch thành công không đồng nghĩa mô hình chạy đúng.** Mọi mô hình lượng tử hóa (INT8/FP16) phải qua cổng kiểm parity với FP32 trên cùng ảnh và cùng tiền xử lý.

## 1. Chốt hợp đồng I/O trước khi export

Ghi rõ trước khi chạy bất kỳ lệnh chuyển đổi nào:

| Hạng mục | Phải cố định |
|---|---|
| Input shape | `[1, 3, H, W]` tĩnh (không để dynamic axes khi build HEF/engine tĩnh) |
| Kênh màu & layout | RGB hay BGR, NCHW hay NHWC |
| Chuẩn hóa | `mean/std` hoặc `/255.0`, thực hiện trong graph hay host |
| Output | Số tensor đầu ra, định dạng decode (anchor/anchor-free), NMS on-chip hay host |
| Tập test khóa | Hash và danh sách file cố định; **tuyệt đối không dùng để calibrate** |

Ba lỗi phổ biến nhất làm mô hình INT8 tụt mAP thảm hại là: sai thứ tự kênh RGB/BGR, sai chuẩn hóa, và lệch letterbox (train giữ tỉ lệ, suy luận resize méo).

## 2. So sánh PTQ và QAT một cách công bằng

Khi nghiên cứu hiệu quả lượng tử hóa (đặc biệt cho tác vụ nhạy chi tiết như làn đường LDW, biển báo nhỏ, hoặc phân đoạn đa nhiệm ADAS):

- **Biến cố định**: cùng kiến trúc, cùng kích thước input, cùng tập train, cùng tập test tách người/buổi quay, cùng phiên bản compiler/runtime.
- **Ba mốc đối chứng tối thiểu**:
  1. `FP32` (ONNX Runtime trên host hoặc độ chính xác gốc).
  2. `PTQ INT8` (calibration trên tập đại diện 500–1000 ảnh lấy từ tập train, ghi rõ cách chọn: ngẫu nhiên, cân bằng lớp, hoặc theo điều kiện ánh sáng ngày/đêm).
  3. `QAT INT8` (fine-tune có fake-quantization mô phỏng sai số làm tròn/cắt ngưỡng trước khi export ONNX/compile).
- **Báo cáo cả chỉ số tổng và lớp khó**: Với biển báo nhỏ, điếu thuốc hoặc vạch làn mờ ban đêm, không chỉ báo mAP/mIoU trung bình mà phải báo **Δ theo từng lớp / từng điều kiện sáng**.

## 3. Quy trình Hailo DFC (chạy trên máy x86_64)

Hailo Dataflow Compiler không chạy trên Raspberry Pi; quá trình build thực hiện trên máy x86_64 (Linux/WSL):

1. Export PyTorch → ONNX opset ổn định, kiểm tra bằng `onnxruntime` trên 20 ảnh mẫu và lưu output tham chiếu.
2. **Parse** ONNX → HAR.
3. **Optimize** (áp dụng calibration hoặc thông số QAT → lượng tử hóa INT8). Đọc log xem có layer nào không hỗ trợ NPU phải fallback về CPU không (như `ConvTranspose2d` hoặc phép toán shuffle lạ).
4. **Compile** HAR → HEF với đúng `hw-arch` (`hailo8l` cho 13 TOPS hoặc `hailo8` cho 26 TOPS — hai kiến trúc không mặc định dùng chung file HEF).
5. Ghi lại phiên bản DFC, HailoRT, lệnh build, và mã hash SHA256 của `.onnx` và `.hef`.

## 4. Cổng kiểm Parity bắt buộc (≥ 20 ảnh đại diện gồm cả ảnh tối/ngược sáng)

- So sánh output của `FP32 ONNX` vs `INT8 HEF/Engine` trên cùng bộ ảnh.
- Chốt ngưỡng trước khi chạy (ví dụ: IoU trung vị của bounding box ≥ 0.90 hoặc sai khác mask mIoU < 1.5%).
- Nếu lệch lớn: kiểm tra theo thứ tự `chuẩn hóa → RGB/BGR → letterbox → giải mã output → ngưỡng NMS`. Không tăng/giảm ngưỡng confidence để che lỗi lượng tử hóa.

## 5. Liên kết

- Đo tốc độ & công suất sau khi lên board: `edge-benchmark-protocol`
- Kiểm tra phần cứng Pi 5 + AI HAT+: `rpi5-hailo-bringup`
