# Xây dựng hệ thống giám sát tài xế tại biên trên Raspberry Pi 5 hướng tới kết hợp hỗ trợ lái xe ADAS

**English Title:** *Development of an Offline Edge-Based Driver Monitoring and Driver Assistance System on Raspberry Pi 5*

---

## 1. Thông tin chung

| Hạng mục | Nội dung |
|---|---|
| **Đơn vị** | Khoa Kỹ thuật Máy tính (KTMT) – Trường Đại học Công nghệ Thông tin (UIT – ĐHQG TP.HCM) |
| **Học phần hiện tại** | **Đồ án 1 (`DA_1`)** — Mốc 1 trong lộ trình 3 mốc liên thông (`Đồ án 1 → Đồ án 2 → KLTN`) |
| **Cán bộ hướng dẫn** | **ThS. Phan Đình Duy** (`duypd@uit.edu.vn`) |
| **Sinh viên thực hiện** | **Trịnh Đông Nhiên** (`24521271`) · **Ông Trí Nguyên** (`24521201`) |
| **Tài liệu gốc đã ký** | [Mẫu đăng ký (Đề cương chi tiết).pdf](Docs/Mẫu%20đăng%20ký%20(Đề%20cương%20chi%20tiết).pdf) *(xác nhận ngày 20/12/2026)* |
| **Phần cứng mục tiêu (ĐA1)** | **Raspberry Pi 5 (4GB RAM, chạy thuần CPU)** + Camera hồng ngoại **NoIR** + đèn **IR 850nm** + nguồn 5V/5A + quạt tản nhiệt + loa/buzzer |
| **Tài liệu điều phối** | [ROADMAP.md](ROADMAP.md) · [HANDOFF.md](HANDOFF.md) · [AGENTS.md](AGENTS.md) |

---

## 2. Mục tiêu & Phạm vi khóa của Đồ án 1

### Làm trong Đồ án 1 (In-Scope)
1. **Hệ thống DMS lõi chạy 100% offline trên CPU Raspberry Pi 5 (4GB RAM)** — không phụ thuộc Internet/4G hay Cloud:
   - Phát hiện **nhắm mắt kéo dài** dựa trên `EAR` (*Eye Aspect Ratio*) / `PERCLOS`.
   - Phát hiện **ngáp** dựa trên `MAR` (*Mouth Aspect Ratio* — chuẩn hóa từ ký hiệu rút gọn "YAW" trong đề cương để không nhầm với góc quay đầu).
   - Phát hiện **quay/cúi đầu mất tập trung** dựa trên `Head Pose` (`Yaw`, `Pitch`, `Roll` qua `cv2.solvePnP`).
2. **Hai cải tiến cốt lõi so với hệ DMS ngưỡng cứng truyền thống:**
   - **Tự hiệu chuẩn theo từng tài xế (`Per-Subject Auto-Calibration`)** trong 5–10 giây đầu khi khởi động, thích nghi với người đeo kính cận, kính râm, khuôn mặt Á Đông và góc ngồi/lắp camera khác nhau.
   - **Đo thời lượng sự kiện theo giây thực tế (`time.monotonic()`)** kết hợp bộ lọc chống nhiễu (`Hysteresis`, `Debounce`, `Cooldown`) giúp ổn định khi FPS trên board dao động.
3. **Cảnh báo cục bộ & Ghi log sự kiện offline:** Phát âm thanh cảnh báo ngay tại chỗ và ghi log sự kiện chuẩn hóa (`.jsonl`) có sẵn trường `adas_context: null` để mở rộng mượt sang Đồ án 2.
4. **Kiểm thử & Đo đạc khoa học:** Đánh giá trên tập công khai (`DMD`, `YawDD`) và tập **tự quay người Việt** (tách `subject-disjoint`) với đủ chỉ số: `Event Recall`, `FPR/giờ`, `Detection Latency`, `FPS Pipeline`, `FPS End-to-End`, `Latency p50/p95`, `CPU %`, `RAM`, `Nhiệt độ SoC` và `vcgencmd get_throttled = 0x0`.

### Cố ý KHÔNG làm trong Đồ án 1 (Out-of-Scope — Dành cho ĐA2 & KLTN)
- Chưa gắn camera thứ 2 hướng ra đường (ADAS lệch làn / xe máy cắt ngang / Context-Aware Fusion) → **Đồ án 2**.
- Chưa dùng mạch tăng tốc AI (AI HAT+ Hailo-8 / Jetson Orin Nano) và chưa nén mô hình QAT INT8 → **Đồ án 2 & KLTN**.
- **Nguyên tắc an toàn tuyệt đối:** Hệ thống chỉ dừng ở mức cảnh báo bằng âm thanh/hình ảnh, **không can thiệp vô-lăng, phanh hay chân ga**.

---

## 3. Kiến trúc tổng quan hệ thống (Đồ án 1)

```text
[Camera NoIR + Đèn IR 850nm]
            │  (Capture Thread — Latest-Frame Queue + time.monotonic())
            ▼
[Tiền xử lý nhẹ: Resize / Grayscale / CLAHE (nếu thiếu sáng)]
            │
            ▼
[Face Landmark Engine trên CPU RPi 5]
  (MediaPipe Face Landmarker / PIPNet-98 ONNX qua BaseFaceAnalyzer)
            │
            ▼
[Trích xuất Hình học: EAR · PERCLOS · MAR · Head Pose (Pitch/Yaw/Roll)]
            │
            ├──► [Pha CALIBRATING (5–10s đầu)] ──► Tính baseline & ngưỡng thích ứng
            │                                       (Median/MAD, bỏ chớp mắt)
            ▼
[Real-time Event FSM (time.monotonic + Hysteresis + Cooldown)]
            │
     ┌──────┴─────────────────────────┐
     ▼                                ▼
[Cảnh báo âm thanh Offline]     [Offline Event Logger (.jsonl)]
 (Thread riêng: aplay/buzzer)    (Chứa sẵn hook `adas_context: null`
                                  cho Đồ án 2 — KHÔNG lưu video mặt thô)
```

---

## 4. Cấu trúc cây thư mục & file dự án (`D:\DA_1`)

```text
D:\DA_1\
├── README.md                              # Tài liệu tổng quan, kiến trúc, cây thư mục & hướng dẫn chạy
├── ROADMAP.md                             # Kế hoạch chi tiết 6 giai đoạn (12–14 tuần), phân công 2 SV & KPI
├── HANDOFF.md                             # Sổ bàn giao sống giữa các phiên làm việc & giữa 2 thành viên
├── AGENTS.md                              # Quy tắc dự án cố định cho Antigravity (phạm vi, thuật ngữ, bảo mật)
├── .gitignore                             # Loại trừ video mặt thô, trọng số lớn, venv, log dài hạn, file tạm
├── requirements-common.txt                # Thư viện Python dùng chung (numpy, opencv, pyyaml, pytest...)
├── requirements-pc.txt                    # Thư viện phát triển & vẽ biểu đồ trên Windows PC
├── requirements-rpi5.txt                  # Thư viện suy luận tối ưu ARM64 trên Raspberry Pi 5
│
├── .agents/                               # Cấu hình tùy biến Antigravity quản lý cục bộ trong DA_1
│   └── skills/                            # 11 Workspace Skills chuyên biệt (tự động nạp bởi Antigravity)
│       ├── dms-verified-build-loop/       # Vòng lặp xây dựng & kiểm thử khóa bước (+ scripts/run_step_gate.py)
│       ├── rpi5-noir-camera-audio-setup/  # Bring-up RPi 5 CPU + NoIR/IR 850nm + Audio offline
│       ├── dms-core-pipeline-calibration/ # Lõi DMS: EAR/MAR/Head Pose, Auto-Calibration, Monotonic FSM
│       ├── dms-dataset-collection-labeling/# Quy trình thu thập, đồng thuận, gán nhãn & replay dữ liệu VN
│       ├── rpi5-python-dev-sync-testing/  # Quy trình dev PC ↔ RPi 5, Git 2 người, pytest không cần cam thật
│       ├── uit-do-an-report-demo-prep/    # Chuẩn viết báo cáo UIT, biểu đồ từ log & kịch bản demo offline
│       ├── de-tai-3-moc-edge-adas-dms/    # Khóa phạm vi 3 mốc (ĐA1 → ĐA2 → KLTN) theo hướng ThS. Duy
│       ├── dms-adas-event-validation/     # Chống data leakage (subject-disjoint) & đo FPR/giờ
│       ├── edge-benchmark-protocol/       # Giao thức đo FPS/Latency p50/p95/CPU/RAM/Nhiệt/Throttle
│       ├── edge-quantization-qat-ptq/     # Chuẩn bị cho ĐA2/KLTN: PTQ/QAT INT8 & parity check
│       └── rpi5-hailo-bringup/            # Chuẩn bị cho ĐA2/KLTN: Bring-up AI HAT+ Hailo-8/8L
│
├── .dsh/
│   └── README.md                          # Bảng tra cứu nhanh 11 skills cục bộ của dự án
│
├── Docs/                                  # Hồ sơ đăng ký, đề cương gốc & tài liệu định hướng đã lưu
│   ├── Mẫu đăng ký (Đề cương chi tiết).pdf# Đề cương đã có chữ ký GVHD & 2 sinh viên (Nguồn chuẩn số 1)
│   ├── Mẫu đăng ký (Đề cương chi tiết).doc
│   ├── de-tai-context-aware-dms-adas-qat.md
│   ├── de-xuat-gv-01-context-aware-dms-adas.md
│   └── ...                                # Danh sách đề tài của khoa KTMT - UIT
│
├── configs/                               # Toàn bộ cấu hình hệ thống bằng YAML (không hard-code ngưỡng)
│   ├── default_rpi5.yaml                  # Cấu hình chạy thực tế trên RPi 5 (Camera NoIR, audio aplay)
│   ├── dev_pc.yaml                        # Cấu hình chạy thử/replay trên laptop Windows
│   └── evaluation.yaml                    # Cấu hình chạy replay chấm điểm Ablation Study
│
├── assets/                                # Tài nguyên tĩnh nhẹ (âm thanh cảnh báo tiếng Việt .wav)
│   └── audio/                             # drowsy_alert.wav, yawn_alert.wav, distraction_alert.wav
│
├── models/                                # Chứa README.md (link tải & SHA256); file nặng (.task/.onnx) nằm trong .gitignore
│   └── README.md
│
├── data/                                  # Dữ liệu thử nghiệm (raw/ & processed/ bị gitignore để bảo mật khuôn mặt)
│   ├── metadata/                          # manifest.csv (khóa split subject-disjoint), consent_log.md
│   ├── annotations/                       # Nhãn sự kiện theo giây thực tế (<clip_id>.csv)
│   ├── raw/                               # [GITIGNORED] Video công khai (DMD, YawDD) & tự quay người Việt
│   └── processed/                         # [GITIGNORED] Các chuỗi metrics trích xuất sẵn để chạy ablation nhanh
│
├── src/                                   # Mã nguồn Python chính (đặt tên gói: dms)
│   └── dms/
│       ├── __init__.py
│       ├── app.py                         # Điểm vào chính (CLI: live / replay / benchmark)
│       ├── config.py                      # Nạp & kiểm tra hợp lệ cấu hình YAML
│       ├── capture/                       # Đọc khung hình đa luồng không trễ (Picamera2, OpenCV V4L2, VideoReplay)
│       ├── perception/                    # Interface BaseFaceAnalyzer + backend MediaPipe & PIPNet-98 ONNX
│       ├── geometry/                      # Tính toán EAR, PERCLOS, MAR, Head Pose (solvePnP + bộ lọc mượt)
│       ├── calibration/                   # Thuật toán Per-Subject Auto-Calibration (Median/MAD + fallback)
│       ├── events/                        # Monotonic FSM (Hysteresis, Cooldown, Face-lost) & Event Schema
│       ├── alerts/                        # Phát âm thanh cảnh báo non-blocking (aplay / buzzer / mock)
│       ├── logging/                       # Ghi log sự kiện JSONL offline & ghi log telemetry phần cứng
│       └── visualization/                 # Vẽ HUD hiển thị demo (tắt hoàn toàn khi benchmark headless)
│
├── scripts/                               # Script dòng lệnh phục vụ thực nghiệm, đánh giá & demo
│   ├── check_hardware_rpi5.sh             # Kiểm tra OS, throttle, nhiệt, camera NoIR, audio → board_info.txt
│   ├── record_dataset.py                  # Ghi video thử nghiệm trên RPi 5 kèm timestamp & preset kịch bản
│   ├── eval_replay.py                     # Chạy đánh giá định lượng (Event Recall, FPR/giờ, Latency, Ablation)
│   ├── run_benchmark.py                   # Đo chuẩn edge-benchmark-protocol (warmup + 180s + p50/p95 + nhiệt)
│   ├── plot_results.py                    # Sinh biểu đồ báo cáo tự động từ benchmarks/results/
│   └── run_demo.sh                        # Lệnh chạy 1 chạm cho buổi bảo vệ Đồ án 1 (offline)
│
├── tests/                                 # Unit & regression tests chạy bằng pytest (không cần camera thật)
│   ├── test_geometry.py                   # Kiểm thử EAR, MAR, Head Pose
│   ├── test_calibration.py                # Kiểm thử Auto-Calibration & lọc outlier chớp mắt
│   ├── test_fsm.py                        # Kiểm thử Monotonic FSM với FakeClock (bất biến theo FPS)
│   └── test_replay_eval.py                # Kiểm thử bộ tính Event Recall & FPR/giờ
│
├── benchmarks/                            # Bằng chứng đo đạc khoa học trên Raspberry Pi 5
│   ├── env/                               # Thông tin phần cứng/OS/nhiệt/throttle (board_info.txt)
│   ├── raw/                               # [GITIGNORED nếu quá lớn] Log từng frame/giây
│   └── results/                           # Bảng tổng hợp CSV/JSON & biểu đồ đưa vào báo cáo
│
├── logs/                                  # [GITIGNORED] Log sự kiện JSONL sinh ra lúc chạy thực tế
│
└── reports/                               # Báo cáo Đồ án 1, slide bảo vệ, hình ảnh sơ đồ & file Excel tiến độ
    ├── figures/                           # Biểu đồ xuất từ benchmarks/results/ & sơ đồ kiến trúc
    └── slides/                            # Slide trình bày trước GVHD / hội đồng
```

---

## 5. Quản lý Skills cục bộ trên Antigravity

Toàn bộ skill chuyên môn được đặt trong [`.agents/skills/`](.agents/skills/) ngay trong thư mục `DA_1` (Antigravity tự động nạp theo cơ chế Workspace Discovery — ưu tiên cao hơn global). Xem bảng phân loại chi tiết tại [`.dsh/README.md`](.dsh/README.md).

- **Nhóm điều phối & thực thi Đồ án 1 (6 skills chuyên biệt):**
  1. `dms-verified-build-loop` *(có kèm `scripts/run_step_gate.py`)* — Vòng lặp xây dựng & kiểm thử khóa bước theo triết lý Lauren Tan (Trust Pyramid + Proof Over Confidence): chưa PASS cổng kiểm thử không được sang bước tiếp theo.
  2. `rpi5-noir-camera-audio-setup` — Bring-up RPi 5 CPU, Camera NoIR, đèn IR 850nm, Audio offline.
  3. `dms-core-pipeline-calibration` — Lõi DMS (MediaPipe/PIPNet-98), EAR/MAR/Head Pose, Auto-Calibration, Monotonic FSM.
  4. `dms-dataset-collection-labeling` — Quy trình tự quay người Việt, đồng thuận, nhãn sự kiện & đánh giá replay.
  5. `rpi5-python-dev-sync-testing` — Môi trường PC ↔ RPi 5, Git 2 người, `pytest` không cần camera thật.
  6. `uit-do-an-report-demo-prep` — Báo cáo chuẩn KTMT–UIT, đối chiếu số liệu & kịch bản demo offline.
- **Nhóm phương pháp khoa học & nối tiếp ĐA2/KLTN (5 skills nền tảng):**
  7. `de-tai-3-moc-edge-adas-dms` · 8. `dms-adas-event-validation` · 9. `edge-benchmark-protocol` · 10. `edge-quantization-qat-ptq` · 11. `rpi5-hailo-bringup`.

---

## 6. Nguyên tắc vận hành & Bảo mật

- **Chạy 100% offline:** Mọi model, âm thanh cảnh báo và log đều nằm cục bộ trên Raspberry Pi 5.
- **Quyền riêng tư (Nghị định 13/2023/NĐ-CP):** Không đẩy video mặt thô lên mạng; không commit thư mục `data/raw/` lên Git; mọi tình nguyện viên tự quay đều được ẩn danh (`S01..Sxx`) và xác nhận đồng thuận.
- **Kỷ luật khoa học:** Mọi số liệu trong báo cáo phải có log thực nghiệm tương ứng trong `benchmarks/results/` và chia tập `subject-disjoint`.
