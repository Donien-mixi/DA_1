# ROADMAP — Kế hoạch Thực hiện Đồ án 1 (`DA_1`)

- **Đề tài:** Xây dựng hệ thống giám sát tài xế tại biên trên Raspberry Pi 5 hướng tới kết hợp hỗ trợ lái xe ADAS
- **Cán bộ hướng dẫn:** ThS. Phan Đình Duy (Khoa KTMT – UIT)
- **Nhóm thực hiện:** Trịnh Đông Nhiên (`24521271`) & Ông Trí Nguyên (`24521201`)
- **Cập nhật lần cuối:** 2026-12-26
- **Nguồn khóa phạm vi:** [Docs/Mẫu đăng ký (Đề cương chi tiết).pdf](Docs/Mẫu%20đăng%20ký%20(Đề%20cương%20chi%20tiết).pdf)

---

## 1. Khóa phạm vi & Chỉ số nghiệm thu Đồ án 1 (Acceptance Criteria)

### Chỉ số mục tiêu (KPIs để bảo vệ Đồ án 1)

| Hạng mục | Chỉ số mục tiêu | Cách đo chuẩn |
|---|---|---|
| **Hoạt động Offline** | 100% không cần Internet / 4G | Ngắt mạng hoàn toàn trên RPi 5 trong lúc chạy & demo |
| **Độ chính xác sự kiện** | `Event Recall ≥ 90%` | Đánh giá replay trên tập `test` tách người (`subject-disjoint`) |
| **Chống báo nhầm** | `FPR/giờ ≤ 1.0` (và chứng minh giảm rõ rệt so với ngưỡng cứng đếm frame) | Bảng Ablation Study trên cùng tập `test` (có kính cận/râm, liếc gương ngắn, nói chuyện, đêm IR) |
| **Tốc độ xử lý (CPU RPi 5)** | `FPS Pipeline ≥ 15–20 FPS` (mục tiêu ≥ 20 FPS ở `640×480` hoặc input tối ưu) | Chạy liên tục ≥ 180 giây sau warmup 100 frame (`edge-benchmark-protocol`) |
| **Độ trễ khung hình** | `Latency p95 ≤ 65 ms` (pipeline) | Báo cáo đủ `p50` và `p95`, lặp ≥ 3 lần |
| **Ổn định phần cứng** | `vcgencmd get_throttled == 0x0`, nhiệt SoC ổn định < 75°C | Đo song song CPU %, RSS RAM, nhiệt độ, dropped frames |

### Ranh giới cố định (KHÔNG làm trong Đồ án 1)
- Không gắn camera thứ 2 hướng ra đường (ADAS) → **Đồ án 2**.
- Không dùng AI HAT+ (Hailo-8/8L) hay Jetson, chưa nén QAT INT8 → **Đồ án 2 & KLTN**.
- Không can thiệp vô-lăng/phanh xe thật — chỉ cảnh báo âm thanh/hình ảnh và ghi log cục bộ.

---

## 2. Lộ trình Thực thi (Cập nhật theo chỉ đạo GVHD: PC-First → Port lên Raspberry Pi 5)

> **Chỉ đạo của ThS. Phan Đình Duy (26/12/2026):** *"Về nội dung và kế hoạch vậy là ổn rồi nhé em. Trước mắt làm trên máy tính trước các giải thuật đi."*
>
> **Chiến lược điều chỉnh thứ tự (không đổi phạm vi 6 nội dung trong Đề cương):**
> - **Chặng 1 — PC-First (Ưu tiên làm ngay):** Xây dựng, tinh chỉnh và kiểm chứng hoàn chỉnh toàn bộ **giải thuật DMS lõi** trên máy tính Windows (dùng webcam + video `YawDD`/`DMD`/tự quay) kèm unit test `pytest` và đánh giá định lượng (`Event Recall`, `FPR/giờ`, Ablation Study).
> - **Chặng 2 — Port sang Raspberry Pi 5 & Phần cứng thật:** Sau khi giải thuật đã chạy chắc trên PC, mới bring-up Raspberry Pi 5 + Camera NoIR + đèn IR 850nm + loa, thu thêm tập đêm IR, chạy benchmark thật trên board và đóng gói Demo + Báo cáo.

*(Thời lượng thiết kế: **12–14 tuần**, bám đủ 6 nội dung trong Đề cương chi tiết).*

### Phase 0 — Khởi tạo dự án & Môi trường Python trên PC *(Tuần 1)*
- **Trạng thái:** `Hoàn thành (PASS Gate)`
- **Hạng mục:**
  - [x] Ký duyệt Phiếu đăng ký & Đề cương chi tiết với ThS. Phan Đình Duy; GVHD xác nhận nội dung & kế hoạch ổn, chỉ đạo làm giải thuật trên PC trước.
  - [x] Khởi tạo bộ 11 Workspace Skills cục bộ tại `.agents/skills/` (bao gồm `dms-verified-build-loop` + `scripts/run_step_gate.py`).
  - [x] Khởi tạo `README.md`, `ROADMAP.md`, `HANDOFF.md`, `AGENTS.md`, `.gitignore` và cấu trúc thư mục dự án.
  - [x] Khởi tạo Git repository (`git init`), kết nối remote `https://github.com/Donien-mixi/DA_1` và push nhánh `main` sạch (đã chặn hoàn toàn `data/raw/`, `data/processed/`, `models/*.task`, `.venv/`).
- **Definition of Done (DoD):** Đã PASS `run_step_gate.py` (`check_env_pc.py` + `test_config.py`).

---

### Phase 1 — Chốt Kiến trúc Giải thuật & Tổng quan DMS/ADAS *(Tuần 1–2 — PC)*
*(Khớp Nội dung 1 trong Đề cương)*
- **Trạng thái:** `Hoàn thành (PASS Gate)`
- **Skill áp dụng:** `de-tai-3-moc-edge-adas-dms`, `dms-core-pipeline-calibration`
- **Hạng mục:**
  - [x] Chốt model landmark nhẹ cho CPU RPi 5: `MediaPipe Face Landmarker` (`.task` float16, 3.76 MB, tắt blendshapes) với interface `BaseFaceAnalyzer` sẵn sàng đổi sang `PIPNet-98 ONNX`.
  - [x] Chốt hợp đồng dữ liệu `FaceMetrics`/`GeometryMetrics` (`src/dms/types.py`) và schema log JSONL v1.0 (`adas_context: null`).
  - [x] Tổng hợp khảo sát giải pháp thương mại VN & thế giới + cơ sở khoa học 6 công bố uy tín vào `reports/architecture_design_da1.md`.
- **DoD:** Đã kiểm chứng nạp thật `FaceLandmarker` và hoàn tất tài liệu thiết kế kiến trúc.

---

### Phase 2 — Lập trình Lõi Giải thuật DMS trên Máy tính *(Tuần 2–5 — PC-First)*
*(Khớp Nội dung 4 trong Đề cương — đẩy lên làm trước theo chỉ đạo GVHD)*
- **Trạng thái:** `Hoàn thành (PASS Gate)`
- **Skill áp dụng:** `dms-core-pipeline-calibration`, `rpi5-python-dev-sync-testing`
- **Hạng mục:**
  - [x] Module `src/dms/capture/`: Capture đa luồng (latest-frame buffer + `time.monotonic()`) hỗ trợ **Webcam PC**, **VideoReplay**, `SyntheticFrameSource` và adapter `PiCamera2FrameSource` (lazy import cho RPi 5).
  - [x] Module `src/dms/perception/`: Interface `BaseFaceAnalyzer`, `FramePreprocessor` (downscale + CLAHE cho NoIR/IR) và `MediaPipeFaceAnalyzer`.
  - [x] Module `src/dms/geometry/`: Tính chuẩn `EAR` (Soukupová & Čech), **Pose-Aware Eye Fusion** (bù góc đầu khi liếc gương), **Time-Weighted PERCLOS** (Wierwille P80), `MAR`, `Head Pose (cv2.solvePnP)` + **One-Euro Filter** (Casiez CHI 2012).
  - [x] Module `src/dms/logging/`, `src/dms/alerts/` (`pc_beep` / `aplay` / `mock` non-blocking) & `src/dms/visualization/hud.py`.
  - [x] Viết `tests/test_capture.py` & `tests/test_geometry.py` (17/17 PASS).
- **DoD:** Đã PASS `run_step_gate.py` Phase 2 (17 tests pass, 0 lỗi cú pháp/guardrails).

---

### Phase 3 — Auto-Calibration & Bộ lọc Thời gian thực Giảm Báo nhầm *(Tuần 5–7 — PC-First)*
*(Khớp Nội dung 5 trong Đề cương — làm ngay sau Phase 2 trên PC)*
- **Trạng thái:** `Hoàn thành (PASS Gate)`
- **Skill áp dụng:** `dms-core-pipeline-calibration`, `dms-adas-event-validation`, `rpi5-python-dev-sync-testing`
- **Hạng mục:**
  - [x] Module `src/dms/calibration/`: `SubjectCalibrator` (8s đầu, cắt 15% EAR thấp kháng chớp mắt + Median/MAD, ngưỡng tương đối, fallback an toàn khi kính râm tối).
  - [x] Module `src/dms/events/`: `DMSEventFSM` dùng `time.monotonic()`, 2 ngưỡng vào/ra (`Hysteresis`), `Cooldown`, `Face-Lost Grace Period`, **bộ lọc dao động phân biệt Ngáp thật vs Nói chuyện**, hỗ trợ đủ 3 mode Ablation.
  - [x] Pipeline hoàn chỉnh `src/dms/pipeline.py` & CLI `src/dms/app.py` (`live` / `--video` / `--smoke-test`).
  - [x] Viết `tests/test_calibration.py` & `tests/test_fsm.py` (kiểm chứng bất biến 10/15/30 FPS, talking vs yawn, mirror glance, JSONL schema).
- **DoD:** Đã PASS `run_step_gate.py` Phase 3 (`28/28 pytest` + `--smoke-test` sinh thật `logs/events_smoke_test.jsonl`). *(Chờ sinh viên test trực tiếp trước webcam laptop để cảm nhận & demo tiến độ cho GVHD).*

---

### Phase 4 — Dữ liệu Kiểm thử & Đánh giá Định lượng Giải thuật *(Tuần 7–9 — PC → RPi 5)*
*(Khớp Nội dung 3 trong Đề cương)*
- **Trạng thái:** `Hoàn thành Đánh giá trên Dữ liệu Công khai thật DMD & YawDD (Còn bổ sung VN-DMS-Self tự quay người Việt)`
- **Skill áp dụng:** `dms-dataset-collection-labeling`, `dms-adas-event-validation`
- **Hạng mục:**
  - [x] Xây dựng `scripts/validate_manifest.py`, `src/dms/evaluation.py`, `scripts/eval_replay.py`, `scripts/plot_results.py`, `scripts/record_dataset.py`, `scripts/prepare_public_datasets.py`, `scripts/extract_public_metrics.py`, `scripts/eval_yawdd.py` và `data/metadata/consent_log.md`.
  - [x] Giải nén chọn lọc & lập manifest tách người `subject-disjoint` cho **DMD** (`manifest_dmd.csv`: 4 tài xế `val`, 9 tài xế `test` / 37.3 phút, 74 sự kiện mắt + 41 ngáp) và **YawDD** (24 clip cân bằng `Normal/Talking/Yawning`).
  - [x] Chạy thực tế **MediaPipe Face Landmarker + Ablation Study 3 cấu hình** trên dữ liệu thật **DMD** (`Event Recall` tăng từ `22.6%` → `85.0%`, `DROWSY_EYE` đạt `90.3%`, `YAWN` tăng `45.2%` → `74.2%`) và **YawDD** (`Yawning Recall` đạt `75.0%`, **`Talking FPR = 0.0%`**, **`Normal FPR = 0.0%`**) → xuất `benchmarks/results/dmd/`, `benchmarks/results/yawdd/` & `reports/figures/dmd_ablation_recall_vs_fpr.png`.
  - [ ] *(Cần sinh viên thao tác)* Tự quay tập **VN-DMS-Self** người Việt bằng `scripts/record_dataset.py` (ngày trên PC + đêm IR 850nm trên RPi 5) để đo chuẩn `FPR/giờ` trên hành trình lái bình thường.
- **DoD:** Hạ tầng chấm điểm, chống rò rỉ dữ liệu, Ablation Study & xuất biểu đồ đã PASS 100% kiểm thử; sẵn sàng nạp dữ liệu thật 1 lệnh duy nhất.

---

### Phase 5 — Bring-up Raspberry Pi 5 + Camera NoIR/IR 850nm & Port Pipeline *(Tuần 9–11 — Hardware)*
*(Khớp Nội dung 2 trong Đề cương — thực hiện sau khi giải thuật trên PC đã vững)*
- **Skill áp dụng:** `rpi5-noir-camera-audio-setup`, `rpi5-python-dev-sync-testing`
- **Hạng mục:**
  - [ ] Cài đặt Raspberry Pi OS 64-bit, nguồn 5V/5A, quạt tản nhiệt chủ động, SSH và tạo `venv --system-site-packages` với `requirements-rpi5.txt`.
  - [ ] Gắn & tinh chỉnh **Camera NoIR + đèn IR 850nm** (chống cháy trắng mặt & lóa tròng kính cận) + cấu hình loa offline `aplay` + lưu `benchmarks/env/board_info.txt`.
  - [ ] Bổ sung adapter `Picamera2` vào `src/dms/capture/` và `aplay` vào `src/dms/alerts/`, port toàn bộ giải thuật từ PC sang chạy offline 100% trên CPU Raspberry Pi 5.
  - [ ] Quay bổ sung tập kiểm thử đêm IR 850nm (`VN-DMS-Self`), khóa `manifest.csv` (`subject-disjoint`) và gán nhãn `data/annotations/`.
- **DoD (Hardware Gate):** `vcgencmd get_throttled == 0x0`; Camera NoIR ổn định ≥ 25–30 FPS ngày & đêm IR; toàn bộ pipeline DMS chạy offline mượt trên Raspberry Pi 5.

---

### Phase 6 — Thực nghiệm Cuối, Benchmark RPi 5, Báo cáo & Demo *(Tuần 11–13)*
*(Khớp Nội dung 6 trong Đề cương)*
- **Skill áp dụng:** `edge-benchmark-protocol`, `dms-adas-event-validation`, `uit-do-an-report-demo-prep`
- **Hạng mục:**
  - [ ] Chạy `scripts/eval_replay.py` khóa cuối trên tập `test` (`subject-disjoint`, bao gồm cả ban ngày, đêm IR 850nm, kính cận, kính râm) cho bảng **Ablation Study** chính thức.
  - [ ] Chạy `scripts/run_benchmark.py` trực tiếp trên Raspberry Pi 5 (headless & có HUD, ≥ 180s, lặp 3 lần) đo FPS Pipeline, FPS End-to-End, Latency p50/p95, CPU %, RAM, Nhiệt độ max, `get_throttled`.
  - [ ] Xuất tự động biểu đồ (`scripts/plot_results.py`) vào `reports/figures/`, hoàn thiện Báo cáo Đồ án 1 (5 chương) & Slide bảo vệ.
  - [ ] Đóng gói lệnh chạy demo 1 chạm `scripts/run_demo.sh`, quay 2 video dự phòng (ngày + đêm IR) và đóng tag Git `v1.0-demo-da1` trước ngày chấm ≥ 48h.
- **DoD:** Hoàn thành báo cáo, slide, toàn bộ số liệu truy vết từ `benchmarks/results/`, demo chạy offline mượt trên Raspberry Pi 5.

---

## 3. Phân công công việc đề xuất cho 2 Sinh viên

*(Có thể điều chỉnh linh hoạt giữa hai bạn nhưng vẫn đảm bảo cả hai cùng hiểu toàn bộ pipeline khi vấn đáp)*

| Giai đoạn | **Trịnh Đông Nhiên (`24521271`)** — *Gợi ý: Kiến trúc lõi AI, Calibration, FSM & Đánh giá* | **Ông Trí Nguyên (`24521201`)** — *Gợi ý: Phần cứng RPi 5, NoIR/IR, Capture, Audio, Data & Benchmark* | Điểm tích hợp chung |
|---|---|---|---|
| **Phase 0–1** | Chốt kiến trúc `src/dms/`, interface `BaseFaceAnalyzer`, viết khung Chương 2 (Lý thuyết EAR/MAR/PnP) | Thiết lập Git/venv/requirements PC & Pi, khảo sát sản phẩm thương mại VN (Chương 1) | Review thiết kế & chốt YAML config |
| **Phase 2** | Hỗ trợ test capture trên PC & định nghĩa chuẩn dữ liệu frame | Lắp đặt RPi 5, Camera NoIR + IR 850nm, chỉnh phơi sáng đêm, Audio `aplay`, chạy `check_hardware_rpi5.sh` | Đạt **Hardware Gate** (`get_throttled=0x0`) |
| **Phase 3** | Tải & lọc tập công khai `YawDD`/`DMD`, viết bộ gán nhãn & kiểm tra `subject-disjoint` | Viết `record_dataset.py`, tổ chức tự quay `VN-DMS-Self` (ngày/đêm IR/kính) & ghi `consent_log.md` | Khóa `manifest.csv` & `annotations/` |
| **Phase 4** | Lập trình `perception/` (MediaPipe / PIPNet-98 ONNX) & `geometry/` (EAR, MAR, Head Pose) + unit tests | Lập trình `capture/` (Picamera2/V4L2 đa luồng), `alerts/` (Audio non-blocking), `logging/` (JSONL) | Chạy tích hợp DMS Baseline offline trên Pi 5 |
| **Phase 5** | Lập trình `calibration/` (Auto-Calibration) & `events/` (Monotonic FSM) + `test_fsm.py` | Tối ưu vòng lặp thực thi & HUD hiển thị nhẹ trên RPi 5, test thực tế góc ngồi/kính/IR | Chốt ngưỡng trên tập `val` |
| **Phase 6** | Chạy `eval_replay.py` (Ablation Study, Event Recall, FPR/giờ), vẽ biểu đồ & viết Chương 3–4 | Chạy `run_benchmark.py` (FPS/Latency/Nhiệt 180s), viết `run_demo.sh`, quay video dự phòng & Chương 4–5 | Tổng duyệt Demo offline & hoàn thiện báo cáo |

---

## 4. Quản lý Rủi ro Kỹ thuật chính

| Rủi ro | Mức độ | Biện pháp giảm thiểu |
|---|---|---|
| **Cháy sáng mặt hoặc lóa tròng kính khi bật IR 850nm** | Cao | Đặt đèn IR lệch trục 15°–30°, giới hạn `ExposureTime`/`AnalogueGain` trong `picamera2`, thử CLAHE nhẹ |
| **Kính râm quá tối che hoàn toàn đồng tử/mí mắt** | Cao | Thiết kế chế độ `fallback` khi Auto-Calibration thất bại, dựa tăng cường vào `Head Pose` & `MAR`, ghi rõ giới hạn trong Chương 5 |
| **FPS trên CPU RPi 5 giảm khi bật GUI hoặc nóng máy** | Trung bình | Bắt buộc dùng quạt tản nhiệt + nguồn 5V/5A; chạy benchmark tách riêng chế độ headless vs GUI; dùng `time.monotonic()` để không sai lệch thời lượng sự kiện |
| **Nhầm lẫn giữa ngáp (`MAR`) và nói chuyện/cười** | Trung bình | Kết hợp ngưỡng `MAR` tương đối sau calibration + yêu cầu thời lượng mở miệng liên tục ≥ 2.0s + kiểm thử riêng bằng nhóm clip `HARD_NEGATIVE_TALK` |

---

## 5. Lộ trình chuyển tiếp sau Đồ án 1 (Để đảm bảo tính liên thông)

- **Sang Đồ án 2 (ADAS + Context-Aware Risk Fusion):**
  - Tái sử dụng nguyên vẹn `src/dms/` làm luồng Cabin; điền dữ liệu từ camera thứ 2 (LDW + xe máy cắt ngang / TTC) vào trường `adas_context` đã để sẵn trong schema sự kiện JSONL.
  - Nâng cấp phần cứng theo góp ý của ThS. Phan Đình Duy (**AI HAT+ Hailo-8 26 TOPS** hoặc **Jetson Orin Nano 8GB**).
- **Sang Khóa luận tốt nghiệp (QAT INT8 + AIoT Store-and-Forward):**
  - Áp dụng skill `edge-quantization-qat-ptq` so sánh công bằng **FP32 vs PTQ vs QAT (INT8)** kế thừa hướng nghiên cứu RIVF 2025 & *TwinMixing* 2026.
  - Nâng lớp `src/dms/logging/` lên **SQLite HMAC-SHA256 + MQTT Store-and-Forward** chống mất sóng 4G.
