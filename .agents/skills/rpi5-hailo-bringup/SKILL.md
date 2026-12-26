---
name: rpi5-hailo-bringup
description: >-
  Bring-up và kiểm tra nền tảng phần cứng Raspberry Pi 5 + AI HAT+ (Hailo-8/8L) + Camera:
  xác minh PCIe link speed, driver/firmware HailoRT, nguồn 5V/5A, nhiệt độ, cờ throttle,
  camera stream thật và kết nối SSH/Remote Desktop. Dùng khi mới dựng board, sau khi cài lại OS
  hoặc chẩn đoán board chạy chậm/rơi frame bất thường.
---

# Bring-up Raspberry Pi 5 + AI HAT+

Mục tiêu: Chứng minh nền tảng phần cứng, nguồn, PCIe, NPU và camera hoạt động ổn định **trước khi tin bất kỳ kết quả mô hình hay FPS nào**.

## 1. Ghi cấu hình môi trường (`board.txt`)

- Board & RAM: `cat /proc/cpuinfo | grep -E "Model|Serial"`, `free -h`.
- OS & Kernel: `uname -a`, `cat /etc/os-release` (khuyến nghị Raspberry Pi OS 64-bit).
- Phiên bản Hailo: `hailortcli fw-control identify`, kiểm tra gói `hailo-all` / `hailort`.

## 2. Xác minh NPU trên PCIe & Nguồn/Nhiệt

1. Kiểm tra thiết bị PCIe nhận diện Hailo (`lspci`) và tốc độ link (`LnkSta`: Gen2 hay Gen3 x1). Nếu bật Gen3 gặp lỗi rớt thiết bị, quay về Gen2 và ghi nhận.
2. Kiểm tra cờ nguồn & nhiệt: `vcgencmd get_throttled` phải trả về `0x0`. Nếu xuất hiện bit undervoltage, phải đổi sang nguồn chuẩn PD 5V/5A trước khi đo đạc.
3. Kiểm tra tản nhiệt: gắn quạt chủ động + heatsink, chạy thử HEF mẫu ít nhất 60 giây bằng `hailortcli run` / `benchmark` để xác nhận nhiệt độ ổn định và không bị nghẽn `/dev/hailo0` bởi tiến trình chạy ngầm khác.

## 3. Kiểm tra Camera & Lưu trữ

- Đo FPS thật của camera (USB cam / Pi Camera Module / IR cam) bằng timestamp thực tế trong pipeline, không tin thông số in trên hộp.
- Với thử nghiệm kéo dài hoặc mang lên phương tiện, ưu tiên SSD NVMe/USB hoặc thẻ nhớ chịu tải tốt, tránh rút nguồn đột ngột gây lỗi filesystem.

## 4. Xử lý nhanh Remote Desktop (nếu dùng GUI qua xrdp)

Theo kinh nghiệm cấu hình trong `thiết lập.txt`, nếu `xrdp` trên Raspberry Pi OS gặp màn hình đen sau khi đăng nhập:
- Kiểm tra log `/var/log/xrdp.log` và `~/.xsession-errors`.
- Đảm bảo không xung đột auto-login trên màn hình chính hoặc chọn môi trường X11/Openbox/XFCE4 gọn nhẹ, hoặc chuyển sang WayVNC / VNC khi chạy Wayland, và ưu tiên chạy inference benchmark ở chế độ **headless qua SSH** để không tốn tài nguyên đồ họa.
