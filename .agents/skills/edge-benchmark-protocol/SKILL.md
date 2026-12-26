---
name: edge-benchmark-protocol
description: >-
  Giao thức đo hiệu năng chuẩn khoa học trên thiết bị biên (Raspberry Pi 5, AI HAT+ Hailo-8/8L, Jetson):
  tách FPS NPU vs FPS pipeline vs FPS end-to-end, latency p50/p95, CPU/RAM, nhiệt độ, throttle và công suất.
  Dùng trước và sau mỗi thay đổi mô hình, độ phân giải hoặc pipeline suy luận.
---

# Giao thức đo hiệu năng thiết bị biên

Mọi con số hiệu năng đưa vào báo cáo đồ án/khóa luận phải **định nghĩa được, lặp lại được và có log thô**.

## 1. Phân biệt rõ 4 khái niệm (không được trộn lẫn)

| Chỉ số | Định nghĩa | Tuyệt đối không gọi là |
|---|---|---|
| **FPS NPU / Engine** | Thông lượng suy luận thuần trên NPU/GPU (ví dụ `hailortcli benchmark`) | FPS hệ thống thực tế |
| **FPS Pipeline** | Số frame đi hết vòng `capture/decode → preprocess → infer → postprocess` mỗi giây | FPS camera |
| **FPS End-to-End** | Số khung hình có quyết định cảnh báo + hiển thị/ghi log MQTT mỗi giây | FPS tắt toàn bộ I/O |
| **Latency (ms)** | Thời gian từ khi nhận frame đến khi phát quyết định cho chính frame đó | Thời gian infer thuần |

## 2. Quy trình một phép đo hợp lệ

1. **Cố định cấu hình**: ghi rõ model + hash file, input size, độ phân giải camera/video đầu vào, headless hay GUI, CPU governor, phiên bản OS/driver/runtime.
2. **Warmup**: bỏ qua tối thiểu 100 frame hoặc 10 giây đầu (tránh sai lệch do JIT, cache, khởi tạo NPU).
3. **Chạy liên tục ≥ 60 giây** (khuyến nghị 180–300 giây cho bài kiểm tra nhiệt) để phát hiện sụt xung (thermal throttling).
4. **Lặp ≥ 3 lần**, báo **p50 và p95** (không chỉ báo max hoặc trung bình che giấu độ trễ đuôi).
5. **Theo dõi đồng thời**:
   - CPU % theo tiến trình và toàn hệ.
   - RSS RAM (kiểm tra rò rỉ bộ nhớ).
   - Nhiệt độ SoC / NPU và cờ trạng thái nguồn/nhiệt trên Pi (`vcgencmd get_throttled` phải là `0x0`).
   - Tỉ lệ rơi frame (dropped frames).
   - Công suất toàn board (nếu có đồng hồ đo USB-C/DC để tính **FPS/Watt**).

## 3. Mẫu bảng báo cáo chuẩn

| Cấu hình | Input | n frame | FPS Pipeline p50/p95 | Latency p50/p95 (ms) | CPU % | RAM (MB) | Nhiệt max (°C) | Throttle | Công suất (W) |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|

Ghi chú kèm bảng: tên board, OS, runtime/compiler version, hash model, chế độ headless/GUI, điều kiện tản nhiệt (quạt/heatsink), ngày đo.
