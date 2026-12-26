# Quản lý Skills của dự án `D:\DA_1`

## Vị trí chuẩn cho Antigravity

Antigravity tự động nạp skill workspace từ `<projectRoot>/.agents/skills/<tên-skill>/SKILL.md`, **không** quét `<projectRoot>/.dsh/skills`.

Toàn bộ skill phục vụ Đồ án 1 (và lộ trình nối tiếp Đồ án 2 → KLTN) được cài đặt tập trung ngay trong `D:\DA_1\.agents\skills\` để dễ quản lý độc lập với 4 plugin global.

## Danh mục 11 Skills trong dự án `DA_1`

### Nhóm 0 — Điều phối & Kiểm thử Khóa bước (Bắt buộc xuyên suốt mọi phiên code)

| Skill | Thành phần | Mục đích |
|---|---|---|
| `dms-verified-build-loop` | `SKILL.md` + `scripts/run_step_gate.py` | Quy trình làm từng bước kết hợp kiểm thử khóa bước (Lauren Tan Trust Pyramid + Proof Over Confidence): sai phải sửa cho đến khi PASS cổng kiểm thử mới được chuyển sang bước tiếp theo |

### Nhóm 1 — Thực thi trực tiếp Đồ án 1 (DMS Offline trên Raspberry Pi 5 CPU)

| Skill | Mục đích |
|---|---|
| `rpi5-noir-camera-audio-setup` | Bring-up phần cứng Đồ án 1: RPi 5 (CPU), Camera NoIR + đèn IR 850nm (chống lóa/glare), nguồn 5V/5A, tản nhiệt và cảnh báo âm thanh offline |
| `dms-core-pipeline-calibration` | Kiến trúc & code lõi DMS: MediaPipe/PIPNet-98 ONNX, EAR/PERCLOS, MAR, Head Pose (`solvePnP`), Auto-Calibration, Monotonic FSM và JSONL log chuẩn hóa sẵn cho ADAS |
| `dms-dataset-collection-labeling` | Chuẩn bị & tự quay dữ liệu người Việt (có đồng thuận), kết hợp DMD/YawDD, định dạng nhãn sự kiện theo timestamp và quy trình đánh giá replay |
| `rpi5-python-dev-sync-testing` | Quy trình dev nhóm 2 người (Windows ↔ RPi 5 ARM64), quản lý `venv`/requirements, Git branching, unit test `pytest` không cần camera thật và cập nhật `HANDOFF.md` |
| `uit-do-an-report-demo-prep` | Viết báo cáo Đồ án 1 chuẩn Khoa KTMT – UIT, đối chiếu số liệu từ log thực nghiệm và kịch bản demo offline trực tiếp trên Raspberry Pi 5 |

### Nhóm 2 — Đánh giá khoa học, Phạm vi & Nối tiếp Đồ án 2 → KLTN

| Skill | Mục đích |
|---|---|
| `de-tai-3-moc-edge-adas-dms` | Thiết kế và khóa phạm vi lộ trình 3 mốc Đồ án 1 → Đồ án 2 → KLTN theo định hướng ThS. Phan Đình Duy (KTMT - UIT) |
| `dms-adas-event-validation` | Chống rò rỉ dữ liệu (`subject/session-disjoint`), làm mượt chuỗi thời gian (temporal smoothing) và đo `FPR/giờ` ở mức Recall cố định |
| `edge-benchmark-protocol` | Giao thức đo FPS NPU / pipeline / end-to-end, latency p50/p95, CPU/RAM, nhiệt độ, `get_throttled` và công suất trên phần cứng biên |
| `edge-quantization-qat-ptq` | Quy trình lượng tử hóa PTQ/QAT, export ONNX, biên dịch HEF/TensorRT và kiểm tra parity FP32 vs INT8 *(chuẩn bị cho ĐA2/KLTN)* |
| `rpi5-hailo-bringup` | Kiểm tra phần cứng Raspberry Pi 5 + AI HAT+ (Hailo-8/8L) + PCIe Gen2/Gen3 *(chuẩn bị khi nâng cấp NPU ở ĐA2/KLTN)* |
