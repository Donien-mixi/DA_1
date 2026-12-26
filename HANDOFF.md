# HANDOFF — Sổ Bàn giao Trạng thái Dự án `DA_1`

> **Mục đích:** Duy trì bối cảnh xuyên suốt giữa 2 thành viên (**Trịnh Đông Nhiên** & **Ông Trí Nguyên**) và giữa các phiên làm việc với Antigravity. Luôn đọc file này đầu phiên và cập nhật cuối mỗi phiên làm việc quan trọng.

---

## 1. Ảnh chụp Trạng thái Hiện tại (Snapshot)

- **Ngày cập nhật:** `2026-12-26`
- **Giai đoạn hiện tại:** `Hoàn tất Chặng 1 (Phase 0 → Phase 4 kèm Thực nghiệm Dữ liệu thật DMD & YawDD + Push GitHub) — Còn thiếu VN-DMS-Self tự quay & Phase 5 (Port RPi 5)`
- **Mốc lớn vừa đạt được:**
  - Đã đẩy sạch toàn bộ dự án `DA_1` lên **`https://github.com/Donien-mixi/DA_1`** (nhánh `main`, đã kiểm định không lọt dữ liệu khuôn mặt/model nặng).
  - Đã xử lý & trích xuất đặc trưng MediaPipe thực tế cho **40 video thật** (16 phiên **DMD** của 13 tài xế thật + 24 clip cân bằng **YawDD** `Normal/Talking/Yawning`).
  - Phát hiện và sửa triệt để 3 lỗi thực địa trên tập `val` của DMD (camera xe thật gắn lệch trục `+24°`, hiệu chỉnh dải MediaPipe `EAR`/`MAR`, nâng cấp bộ lọc ngáp trơn `mean(|ΔMAR|)`), khóa vĩnh viễn bằng regression test.
  - Kết quả thực nghiệm trên tập khóa `test` **DMD** (9 tài xế, 37.3 phút, nhịp 15 FPS): `baseline_frame_count` **22.6%** → `fixed_monotonic` **80.7%** → **`proposed_adaptive` 85.0%** (`DROWSY_EYE` **90.3%**, `YAWN` tăng từ **45.2% → 74.2%**). Trên **YawDD** (24 clip thật): `Yawning Recall` tăng **62.5% → 75.0%** với **`0.0%` báo nhầm** trên toàn bộ clip `Talking` và `Normal`.
- **Trạng thái Code / Test:** **`32/32 pytest PASS`**, `compileall` 40 file sạch lỗi, `MANIFEST_OK` (0 rò rỉ dữ liệu) trên cả `manifest_synthetic.csv` lẫn `manifest_dmd.csv`.

---

## 2. Quyết định Kỹ thuật & Phạm vi đã Khóa (Decision Log)

| Ngày | Hạng mục | Quyết định đã khóa | Ghi chú / Nguồn |
|---|---|---|---|
| 2026-12-20 | Tên & Phạm vi ĐA1 | **DMS lõi offline trên CPU Raspberry Pi 5 (4GB)**; chưa gắn camera 2 ADAS, chưa dùng AI HAT+, chưa nén QAT | Đề cương chi tiết đã ký |
| 2026-12-20 | An toàn hệ thống | Chỉ cảnh báo bằng âm thanh/hình ảnh & ghi log cục bộ; **không can thiệp vô-lăng/phanh** | Đề cương chi tiết (trang 4) |
| 2026-12-26 | Chuẩn hóa thuật ngữ | Chuẩn hóa ngáp = **`MAR`** (*Mouth Aspect Ratio*), quay đầu = **`Yaw`** (*Head Pose*) | Đề cương ghi rút gọn "ngáp dựa trên thông số YAW" — cần thống nhất dùng `MAR` trong code và chú thích rõ trong báo cáo |
| 2026-12-26 | Quản lý Skills | Toàn bộ skill dự án lưu tập trung tại `D:\DA_1\.agents\skills\` (độc lập với 4 plugin global) | Antigravity tự động nạp từ `.agents/skills/` |
| 2026-12-26 | Chiến lược thực thi | **PC-First → Port lên Raspberry Pi 5** (làm xong & kiểm chứng giải thuật DMS trên PC trước khi bring-up phần cứng Pi 5 + NoIR/IR) | ThS. Phan Đình Duy xác nhận đề cương ổn & chỉ đạo *"Trước mắt làm trên máy tính trước các giải thuật đi"* |
| 2026-12-26 | Quy trình AI Build & Test | Áp dụng bắt buộc **`dms-verified-build-loop`** (Lauren Tan Trust Pyramid + Step-Gated Loop + `scripts/run_step_gate.py`): sai phải sửa cho đến khi PASS Gate A/B/C mới sang bước tiếp theo | Ghi khóa trong `AGENTS.md` |
| 2026-12-26 | Khả năng mở rộng ĐA2 | Schema log JSONL của ĐA1 chừa sẵn trường `"adas_context": null` và tách interface `BaseFaceAnalyzer` | Chuẩn bị ghép ADAS & QAT ở ĐA2/KLTN không phải viết lại lõi |

---

## 3. Checklist Phần cứng & Môi trường (Cập nhật thực tế)

| Thiết bị / Môi trường | Trạng thái | Thông tin ghi nhận |
|---|---|---|
| **Raspberry Pi 5 (4GB RAM)** | Đã có phần cứng *(chưa lưu `board_info.txt`)* | Cần chạy `scripts/check_hardware_rpi5.sh` ở Phase 2 |
| **Nguồn USB-C PD 5V/5A + Quạt tản nhiệt** | Cần xác nhận | Bắt buộc kiểm tra `vcgencmd get_throttled == 0x0` |
| **Camera NoIR + Đèn IR 850nm** | Cần lắp & kiểm thử | Cần đo FPS thực ở `640×480` ngày & phòng tối |
| **Loa cảnh báo / Buzzer offline** | Cần chọn & test | Ưu tiên loa USB/3.5mm phát `.wav` qua `aplay` |
| **Python trên máy Windows PC** | **Đã dựng `.venv` CPython 3.11.9** | Đã cài `mediapipe 0.10.21`, `opencv 4.11`, `onnxruntime 1.32`, `pytest`, `matplotlib`, `pandas` (`check_env_pc.py` PASS) |
| **Model Landmark (`face_landmarker.task`)** | **Đã tải & xác minh SHA256** | `models/face_landmarker.task` (3.76 MB, float16, chạy offline 100%) |
| **Git Repository** | **Đã đồng bộ lên GitHub (`main`)** | `https://github.com/Donien-mixi/DA_1` *(lưu ý: repo hiện đang để Public; `.gitignore` đã chặn sạch toàn bộ video/ảnh khuôn mặt trong `data/raw/`)* |
| **Backend AI ưu tiên trên RPi 5 CPU** | Chưa benchmark chọn chính | So sánh `MediaPipe Face Landmarker` vs `YuNet + PIPNet-98 ONNX` |

---

## 4. Việc cần làm tiếp theo (Next Actions)

1. **Chạy thử trực tiếp trên Webcam Laptop Windows để demo giải thuật cho ThS. Phan Đình Duy:**
   ```powershell
   $env:PYTHONPATH="src"; .\.venv\Scripts\python.exe -m dms.app --config configs/dev_pc.yaml
   ```
   *(Ngồi nhìn thẳng 8s để Auto-Calibration tự học góc gắn camera + ngưỡng mắt/miệng cá nhân; nhấn `c` hiệu chuẩn lại, `q` thoát).*
2. **Thu thập tập `VN-DMS-Self` (tài xế người Việt có đồng thuận — mảnh ghép cuối của Phase 4):**
   - Dùng `.\.venv\Scripts\python.exe scripts\record_dataset.py --subject S01 --lighting day --glasses none` để quay các phiên lái bình thường + liếc gương + nói chuyện + kịch bản nguy hiểm (giúp đo `FPR/giờ` thực tế ở điều kiện lái bình thường, bổ sung cho tập DMD vốn toàn phiên diễn buồn ngủ liên tục).
3. **Chuyển sang Chặng 2 — Phase 5 (Bring-up Raspberry Pi 5 + Camera NoIR + đèn IR 850nm + Audio `aplay`):**
   - Trên Raspberry Pi 5: `git clone https://github.com/Donien-mixi/DA_1.git`, tạo `venv --system-site-packages`, cài `requirements-rpi5.txt`, chạy `configs/default_rpi5.yaml` và đo benchmark thực tế (`FPS`, `Latency p50/p95`, nhiệt độ, `vcgencmd get_throttled == 0x0`).

---

## 5. Vấn đề tồn đọng / Rủi ro đang mở (Blockers & Open Questions)

- [ ] **Chưa chốt mẫu đèn IR 850nm & camera NoIR cụ thể** (CSI Picamera2 hay USB UVC IR) → cần ghi chính xác mã linh kiện vào mục 3 khi đã gắn lên board.
- [ ] **Chưa điền ngày bắt đầu/kết thúc cụ thể và bảng Excel phân công tuần của khoa** (trong PDF đề cương đang để `.../.../2027`) → cập nhật ngay khi Khoa KTMT mở đợt đăng ký chính thức.
- [ ] **File tạm Word `~$u đăng ký (Đề cương chi tiết).doc`** đang nằm ở root `D:\DA_1` (đã thêm vào `.gitignore` để không lọt lên Git).

---

## 6. Nhật ký Phiên làm việc (Session Log)

### 2026-12-26 (Cập nhật 4) — Push GitHub & Thực nghiệm MediaPipe trên Dữ liệu thật DMD (13 tài xế) + YawDD (24 clip)
- **Đã hoàn thành:**
  - Push toàn bộ repo sạch lên `https://github.com/Donien-mixi/DA_1` (nhánh `main`).
  - Giải nén chọn lọc 16 phiên `*_rgb_face.mp4` + JSON của DMD (13 tài xế) và trích xuất đặc trưng MediaPipe thật cho 40 video thật (16 DMD + 24 YawDD Mirror).
  - Sửa 3 lỗi thực địa phát hiện trên tập `val` của DMD (camera lệch trục `+24°`, dải EAR/MAR MediaPipe, bộ lọc ngáp trơn `mean(|ΔMAR|)`), khóa bằng regression tests (`32/32 pytest PASS`).
  - Xuất báo cáo & biểu đồ thực tế tại `benchmarks/results/dmd/ablation_report.md`, `benchmarks/results/yawdd/yawdd_report.md` và `reports/figures/dmd_ablation_recall_vs_fpr.png`.

### 2026-12-26 (Cập nhật 3) — Hoàn thành Chặng 1 (Phase 0 → Phase 4 PC-First) qua toàn bộ Cổng Kiểm thử
- **Đã hoàn thành:**
  - Phase 0 & 1: `.venv` CPython 3.11.9, `requirements-*.txt`, `configs/*.yaml`, tải `models/face_landmarker.task` (SHA256 xác minh), `reports/architecture_design_da1.md`, `scripts/check_env_pc.py` → `run_step_gate.py` PASS.
  - Phase 2: Toàn bộ `capture/`, `perception/`, `geometry/` (EAR, Pose-Aware Eye Fusion, Time-Weighted PERCLOS, MAR, `solvePnP`, One-Euro Filter), `visualization/hud.py` → `17/17 pytest` PASS.
  - Phase 3: `calibration/` (Blink-Immune Auto-Calibration + Fallback), `events/` (Monotonic FSM + Talking Guard + Hysteresis + 3 mode Ablation), `alerts/`, `logging/` (JSONL v1.0), `pipeline.py`, `app.py` → `28/28 pytest` + `--smoke-test` PASS.
  - Phase 4: `validate_manifest.py`, `evaluation.py`, `eval_replay.py`, `plot_results.py`, `record_dataset.py`, `generate_synthetic_eval.py`, `consent_log.md` → `31/31 pytest` + xuất bảng Ablation (`benchmarks/results/ablation_report.md`) & biểu đồ (`reports/figures/ablation_recall_vs_fpr.png`) PASS.
- **Kế tiếp:** Sinh viên chạy live test trên webcam PC, tải `YawDD`/`DMD` + tự quay `VN-DMS-Self`, sau đó chuyển sang Phase 5 (Port lên Raspberry Pi 5 + NoIR/IR 850nm).

### 2026-12-26 (Cập nhật 2) — Tạo skill kiểm thử khóa bước `dms-verified-build-loop`
- **Đã hoàn thành:** Tạo `.agents/skills/dms-verified-build-loop/SKILL.md` (tích hợp Lauren Tan Trust Pyramid & Proof Over Confidence) cùng script thực thi `scripts/run_step_gate.py`, chạy tự kiểm thử xác nhận cả luồng `PASS (exit 0)` lẫn `FAIL (exit 1)`, và khóa thành luật bắt buộc trong `AGENTS.md`.

### 2026-12-26 (Cập nhật) — Phản hồi duyệt đề cương từ ThS. Phan Đình Duy
- **Phản hồi GVHD:** *"Về nội dung và kế hoạch vậy là ổn rồi nhé em. Trước mắt làm trên máy tính trước các giải thuật đi."*
- **Cập nhật kế hoạch:** Đảo thứ tự ưu tiên trong `ROADMAP.md` và `HANDOFF.md` sang chiến lược **PC-First (Phase 0 → 4: Giải thuật DMS + Auto-Calibration + Monotonic FSM + Replay Eval trên PC) → Hardware Port (Phase 5–6: Raspberry Pi 5 + NoIR/IR 850nm + Benchmark + Demo)**.

### 2026-12-26 — Khởi tạo kế hoạch dự án & hệ thống Skills cục bộ
- **Người/Agent thực hiện:** Trịnh Đông Nhiên + Antigravity
- **Đã hoàn thành:**
  - Đọc và khóa phạm vi theo `Docs/Mẫu đăng ký (Đề cương chi tiết).pdf`.
  - Kiểm tra Antigravity Marketplace (không có sẵn skill đặc thù cho RPi 5 NoIR/DMS/UIT) → tự thiết kế & cài đặt 5 skill mới trong `.agents/skills/` bổ sung cho 5 skill hiện có (tổng 10 skills).
  - Tạo `README.md`, `ROADMAP.md`, `HANDOFF.md`, `AGENTS.md`, `.gitignore`, cập nhật `.dsh/README.md` và khởi tạo cây thư mục khung.
- **Kế tiếp:** Khởi tạo Git, viết `requirements-*.txt`, `configs/*.yaml` và bắt đầu Hardware Gate trên Raspberry Pi 5.

---

## 7. Checklist trước khi kết thúc mỗi phiên làm việc

- [ ] Chạy `pytest` xác nhận không làm hỏng unit tests (khi đã có code).
- [ ] Đảm bảo không có video mặt thô hoặc file model nặng nằm ngoài `.gitignore`.
- [ ] Cập nhật mục **1 (Snapshot)**, **4 (Next Actions)** và thêm 1 dòng vào **6 (Session Log)** của file này.
- [ ] Đánh dấu `[x]` các hạng mục vừa xong trong `ROADMAP.md`.
