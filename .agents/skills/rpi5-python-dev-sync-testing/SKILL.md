---
name: rpi5-python-dev-sync-testing
description: >-
  Quy trình phát triển, đồng bộ code và kiểm thử tự động cho dự án Python DMS chạy đa môi trường
  (máy tính Windows phát triển ↔ Raspberry Pi 5 ARM64) với nhóm 2 sinh viên: cấu trúc venv/requirements
  tách biệt PC và Pi, đồng bộ SSH/Git, unit test bằng pytest không cần camera thật, kiểm tra chất lượng
  code và quy tắc cập nhật ROADMAP/HANDOFF sau mỗi phiên làm việc. Dùng khi thiết lập repo, cấu hình
  môi trường Python trên PC/Pi, viết unit test hoặc phối hợp Git giữa 2 thành viên.
---

# Quy trình Phát triển, Đồng bộ & Kiểm thử (Windows PC ↔ Raspberry Pi 5)

## 1. Cấu trúc môi trường Python tách biệt (PC vs Raspberry Pi 5)

Không dùng chung một file `requirements.txt` cứng vì `picamera2` chỉ có trên Raspberry Pi OS (`apt`), còn một số bánh xe (wheel) cho `aarch64` khác với `win_amd64`:
- `requirements-common.txt`: `numpy`, `opencv-python-headless` (hoặc `opencv-python` khi cần GUI trên PC), `PyYAML`, `scipy`, `pytest`, `pydantic` (tùy chọn).
- `requirements-pc.txt`: kế thừa `-r requirements-common.txt` + công cụ vẽ biểu đồ báo cáo (`matplotlib`, `pandas`), `mediapipe` / `onnxruntime`.
- `requirements-rpi5.txt`: kế thừa `-r requirements-common.txt` + gói tương thích ARM64 (`onnxruntime`, `mediapipe` bản hỗ trợ aarch64/Python tương ứng). Tạo venv trên Pi bằng:
  ```bash
  python3 -m venv .venv --system-site-packages
  source .venv/bin/activate
  pip install -r requirements-rpi5.txt
  ```
  *Lý do dùng `--system-site-packages`:* để truy cập trực tiếp `picamera2` và `libcamera` cài sẵn từ hệ điều hành Raspberry Pi OS.

## 2. Quy trình phối hợp Git cho nhóm 2 sinh viên (Nhiên & Nguyên)

- Nhánh `main`: luôn ở trạng thái chạy được (pass `pytest`), chỉ merge sau khi thành viên còn lại review hoặc test chạy replay không lỗi.
- Nhánh tính năng theo chuẩn đặt tên:
  - `feat/<module>` (ví dụ: `feat/auto-calibration`, `feat/ear-mar-fsm`, `feat/noir-capture`)
  - `exp/<experiment>` (ví dụ: `exp/pipnet98-vs-mediapipe`)
  - `docs/<topic>` (ví dụ: `docs/report-chapter3`)
- **Tuyệt đối không commit vào Git:**
  - Video/ảnh dữ liệu khuôn mặt (`data/raw/`, `data/processed/`)
  - Trọng số model dung lượng lớn (`models/*.onnx`, `models/*.task`, `models/*.pth` — chỉ commit file `models/README.md` kèm link tải & mã SHA256)
  - File log thô dài hạn (`logs/*.jsonl`, `benchmarks/raw/*.csv` chỉ giữ bản tổng hợp cần cho báo cáo)
  - File tạm của Word/Office (`~$*.doc*`).

## 3. Đồng bộ & Chạy thử nhanh sang Raspberry Pi 5

- Khuyến nghị đồng bộ bằng `git pull` trên Raspberry Pi 5 (sạch, có lịch sử phiên bản) hoặc `scp`/`rsync` khi debug nóng:
  ```powershell
  # Từ Windows PowerShell (khi debug nhanh 1 file/thư mục src)
  scp -r src configs pi@<RPI5_IP>:~/DA_1/
  ```
- Mọi script chạy benchmark hoặc kiểm thử dài trên Pi nên chạy **headless qua SSH** (dùng `tmux` để không rớt tiến trình nếu mất mạng Wi-Fi).

## 4. Chiến lược Kiểm thử Tự động (`pytest`) không phụ thuộc phần cứng

Thiết kế code sao cho **80% logic cốt lõi có thể test tức thời trên máy Windows** mà không cần cắm Raspberry Pi hay camera thật:
1. **`tests/test_geometry.py`**: Kiểm tra công thức EAR, MAR và Head Pose (`solvePnP`) với bộ tọa độ landmark tổng hợp (mắt mở/mắt nhắm, miệng khép/ngáp, quay đầu ±30°).
2. **`tests/test_calibration.py`**: Kiểm tra Auto-Calibration lọc được chớp mắt (outlier), tính đúng ngưỡng thích ứng và fallback an toàn khi thiếu mẫu.
3. **`tests/test_fsm.py`**: Kiểm tra State Machine bằng **đồng hồ giả lập (`FakeClock`)** để chứng minh:
   - Chớp mắt 0.3s → KHÔNG báo động.
   - Nhắm mắt 1.6s ở 10 FPS lẫn 30 FPS → ĐỀU báo động đúng tại ~1.5s (chứng minh bất biến với biến động FPS!).
   - Hysteresis & Cooldown chặn nhấp nháy cảnh báo.
4. **`tests/test_replay_eval.py`**: Chạy kiểm thử hồi quy (regression test) trên file chuỗi metrics mẫu + file annotation mẫu để đảm bảo script tính `Event Recall`, `FPR/giờ` và `Detection Latency` ra đúng kết quả.

## 5. Kỷ luật cập nhật `HANDOFF.md` & `ROADMAP.md`

Cuối mỗi buổi làm việc hoặc trước khi bàn giao giữa 2 thành viên / giữa các phiên chat với Agent:
1. Chạy `pytest` xác nhận mọi bài test pass.
2. Cập nhật phần **Trạng thái hiện tại**, **Thay đổi mới nhất**, **Blockers** và **3 việc cần làm tiếp theo** trong `HANDOFF.md`.
3. Đánh dấu tiến độ hoàn thành các hạng mục trong `ROADMAP.md`.
