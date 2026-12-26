---
name: rpi5-noir-camera-audio-setup
description: >-
  Cài đặt, cấu hình và chẩn đoán phần cứng đặc thù cho Đồ án 1 trên Raspberry Pi 5 4GB (thuần CPU):
  Camera hồng ngoại NoIR (Picamera2/rpicam-apps hoặc USB UVC), đèn IR 850nm chống lóa ban đêm,
  nguồn 5V/5A, tản nhiệt chủ động và hệ thống cảnh báo âm thanh offline (ALSA/loa USB/3.5mm/buzzer).
  Dùng khi mới lắp đặt phần cứng Đồ án 1, cấu hình camera NoIR thiếu sáng, xử lý rơi frame capture
  hoặc kiểm tra âm thanh cảnh báo trên Raspberry Pi 5.
---

# Cài đặt & Kiểm tra Phần cứng Đồ án 1 (Raspberry Pi 5 CPU + NoIR/IR 850nm + Audio)

> **Lưu ý phạm vi Đồ án 1:** Giai đoạn này chạy thuần trên **CPU của Raspberry Pi 5 4GB**, **chưa** gắn AI HAT+ (Hailo-8) và **chưa** gắn camera ADAS thứ 2. Khi nâng cấp AI HAT+ ở Đồ án 2, chuyển sang dùng thêm skill `rpi5-hailo-bringup`.

## 1. Kiểm tra nền tảng Raspberry Pi 5 (trước khi chạy code)

Chạy và lưu kết quả vào `benchmarks/env/board_info.txt`:

```bash
uname -a
cat /etc/os-release
free -h
vcgencmd get_throttled
vcgencmd measure_temp
```

Điều kiện đạt:
- OS: **Raspberry Pi OS 64-bit** (`aarch64`).
- `vcgencmd get_throttled` phải trả về **`0x0`** (không sụt áp nguồn, không quá nhiệt). Nếu khác `0x0`, bắt buộc đổi nguồn chuẩn **USB-C PD 5V/5A** và gắn **Active Cooler / quạt tản nhiệt**.

## 2. Xác minh & Tinh chỉnh Camera NoIR + Đèn IR 850nm

### 2.1. Kiểm tra thiết bị camera
- **Nếu dùng Pi Camera Module NoIR (CSI):**
  ```bash
  rpicam-hello --list-cameras
  rpicam-still -n -o test_noir.jpg --width 640 --height 480
  ```
  Trong Python trên Raspberry Pi OS 64-bit mới, ưu tiên dùng **`picamera2`** (khởi tạo `venv` với `--system-site-packages` để dùng `picamera2` cài từ `apt`: `sudo apt install -y python3-picamera2`).
- **Nếu dùng USB IR Camera (UVC):**
  ```bash
  v4l2-ctl --list-devices
  v4l2-ctl -d /dev/video0 --list-formats-ext
  ```
  Ưu tiên định dạng `MJPG` ở độ phân giải `640x480` @ 30 FPS để giảm băng thông USB và tải CPU.

### 2.2. Tinh chỉnh ánh sáng IR 850nm (tránh lỗi thực tế)
Hai lỗi phổ biến nhất với camera NoIR + đèn IR 850nm:
1. **Cháy sáng khuôn mặt (IR washout):** Đèn IR chiếu thẳng quá gần (< 40 cm) làm vùng trán/mũi trắng xóa, mất landmark mắt/miệng.
   - *Cách xử lý:* Đặt đèn IR lệch nhẹ trục ống kính hoặc khuếch tán nhẹ; khóa/giới hạn `ExposureTime` và `AnalogueGain` trong `picamera2` (hoặc giảm `exposure_time_absolute` với V4L2).
2. **Phản chiếu chấm trắng trên tròng kính cận/kính râm (IR glare):**
   - *Cách xử lý:* Đặt đèn IR lệch góc 15°–30° so với mặt phẳng kính (trên/dưới hoặc lệch bên camera), không đặt đồng trục trực diện với mắt kính.
3. **Màu hồng tím ban ngày (do không có bộ lọc IR-cut):**
   - Với tác vụ DMS, ưu tiên kiểm thử ảnh **grayscale hoặc chuyển đổi ổn định độ tương phản (CLAHE nhẹ)** khi chạy trong điều kiện chuyển tiếp ngày ↔ đêm để model landmark không bị sốc màu.

### 2.3. Nguyên tắc đọc khung hình không trễ (Zero-Lag Capture)
- Không gọi `cap.read()` đồng bộ trực tiếp trong vòng lặp suy luận chậm (sẽ bị tích tụ buffer cũ → tăng latency giả).
- Dùng **luồng đọc camera riêng (latest-frame buffer / queue kích thước 1)** chỉ giữ frame mới nhất kèm timestamp `time.monotonic()`.
- Luôn đo FPS camera thực tế trong 60 giây trước khi ghép model AI.

## 3. Cấu hình Cảnh báo Âm thanh Offline

Kiểm tra thiết bị phát âm thanh:
```bash
aplay -l
speaker-test -t wav -c 2 -l 1
```

Nguyên tắc lập trình cảnh báo âm thanh trong DMS:
- **Không chặn vòng lặp chính (Non-blocking):** Phát file `.wav` cảnh báo tiếng Việt hoặc tiếng beep ngắn trên thread/queue riêng (`aplay` subprocess hoặc `sounddevice`/`pygame.mixer`).
- **Hỗ trợ fallback:** Nếu chưa gắn loa USB/Bluetooth/DAC, cho phép cấu hình `audio.backend: "none" | "aplay" | "gpio_buzzer"` trong YAML để vẫn chạy test headless qua SSH.
- **Chống spam âm thanh:** Áp dụng cơ chế `cooldown` (ví dụ 2.5–3.0 giây giữa 2 lần phát cho cùng 1 cảnh báo đang duy trì).

## 4. Checklist nghiệm thu phần cứng (Hardware Gate)

- [ ] `vcgencmd get_throttled == 0x0` sau 5 phút chạy tải CPU.
- [ ] Camera NoIR đọc ổn định ≥ 25–30 FPS ở `640x480` cả ban ngày lẫn phòng tối bật IR 850nm.
- [ ] Ảnh ban đêm IR thấy rõ mí mắt, đồng tử và khóe miệng (không cháy trắng mặt, không lóa đè tròng kính).
- [ ] Âm thanh cảnh báo phát trễ < 200 ms, không làm đứng FPS của luồng camera.
