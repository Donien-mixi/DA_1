---
name: dms-verified-build-loop
description: >-
  Quy trình thực thi và kiểm thử khóa bước (Step-Gated Build-Verify-Fix Loop) để AI xây dựng
  đề tài DMS trên PC và Raspberry Pi 5 một cách tin cậy, kết hợp triết lý Trust Pyramid và
  Proof-Over-Confidence của Lauren Tan (@poteto / pstack). Bắt buộc kích hoạt trong mọi phiên
  lập trình, sửa lỗi, tích hợp hoặc chạy thực nghiệm cho dự án DA_1: mỗi bước đều phải vượt qua
  cổng kiểm thử code và kiểm thử thực thi thực tế (scripts/run_step_gate.py) cho đến khi ĐÚNG
  hoàn toàn mới được phép chuyển sang bước tiếp theo.
---

# Vòng lặp Xây dựng & Kiểm thử Khóa Bước cho `DA_1` (Lauren Tan Trust Pyramid + Step-Gated Loop)

> **Nguyên tắc tối thượng:** *"Don't scale code generation before you scale trust."* (Lauren Tan)
> AI **tuyệt đối không được** tự tuyên bố "đã xong" dựa trên cảm tính, và **tuyệt đối không được** bước sang bước $k+1$ khi bước $k$ chưa vượt qua đầy đủ các cổng kiểm thử xác định (deterministic verification gates) kèm bằng chứng chạy thực tế.

---

## 1. Tháp Tin cậy Ngược (Inverse Trust Pyramid) áp dụng cho `DA_1`

Thay vì chỉ dặn AI bằng lời nhắc dài dòng, chất lượng dự án `DA_1` được bảo vệ từ dưới lên theo 4 tầng:

1. **Tầng 1 — Kiến trúc Khóa Lỗi (*Enforceable Architecture*):**
   - Mỗi chức năng tách đúng module trong `src/dms/` (`capture`, `perception`, `geometry`, `calibration`, `events`, `alerts`, `logging`, `visualization`).
   - Không hard-code ngưỡng DMS trong code Python — mọi ngưỡng phải nạp từ `configs/*.yaml`.
   - Chuẩn hóa biến: `MAR` cho ngáp (*Mouth Aspect Ratio*), `Yaw/Pitch/Roll` cho hướng đầu; cấm dùng `YAW` cho độ mở miệng.
   - Đồng hồ đo sự kiện phải nhận thời gian đơn điệu (`time.monotonic()` hoặc `Clock` inject được) để `pytest` kiểm chứng được bất biến theo FPS.
2. **Tầng 2 — Kiểm tra Xác định Tự động (*Deterministic Checks & Tests*):**
   - Kiểm tra cú pháp (`compileall`), kiểm tra hợp lệ YAML, kiểm tra quy tắc kiến trúc dự án và chạy bộ `pytest` (unit test của bước hiện tại + regression toàn bộ bước cũ).
   - **Quy tắc Lauren Tan cho lỗi lặp lại:** Hễ gặp một lỗi logic/tích hợp (ví dụ: sai trục `Pitch`, chớp mắt làm tụt ngưỡng calibration, sai schema JSONL), **bắt buộc viết 1 unit test tái hiện lỗi đó trước khi sửa** để lỗi không bao giờ quay lại ở các bước sau.
3. **Tầng 3 — Kiểm chứng Thực thi Thực tế (*Proof Over Confidence*):**
   - Một lần `pytest` xanh trên dữ liệu giả là điều kiện cần, **chưa đủ**. Mọi bước có đầu ra vận hành đều phải chạy lệnh thực thi thật (replay video / chuỗi khung hình giả lập / sinh file log JSONL / đo FPS thực) và kiểm tra chính dữ liệu đầu ra trên đĩa.
4. **Tầng 4 — Quy tắc Ngôn ngữ Tự nhiên (`AGENTS.md`, `HANDOFF.md`, `ROADMAP.md`):**
   - Chỉ là lớp điều phối trên cùng, luôn phải đồng bộ sau khi Tầng 1–3 đã xác nhận `PASS`.

---

## 2. Vòng lặp Khóa Bước Bắt buộc (Strict Step-Gated Execution Loop)

Khi xây dựng bất kỳ phần nào của đề tài `DA_1`, AI phải tuân thủ đúng vòng lặp 5 chặng sau cho **từng bước nhỏ một** (*Start Small — Agent Ladder*):

```text
[Bước k]
   │
   ▼
(1) KHÓA TIÊU CHÍ NGHIỆM THU (Step Contract & Repro-First)
    - Nêu rõ: Mục tiêu bước k, file thay đổi, lệnh kiểm thử (Gate A/B/C) và bằng chứng cần đạt.
   │
   ▼
(2) THỰC THI PHẠM VI HẸP (Scoped Implementation)
    - Chỉ viết/sửa code + test thuộc đúng bước k. Cấm code tràn sang bước k+1.
   │
   ▼
(3) CHẠY CỔNG KIỂM THỬ TỰ ĐỘNG (Run Verification Gate)
    - Chạy: python .agents/skills/dms-verified-build-loop/scripts/run_step_gate.py ...
    - Kiểm tra đủ 3 lớp:
        • Gate A (Static & Architecture): compileall, YAML hợp lệ, guardrail kiến trúc DA_1
        • Gate B (Automated Tests): pytest bước k + toàn bộ regression tests trước đó
        • Gate C (Runtime Proof): chạy thực thi thật (--verify-cmd) & xác minh file đầu ra (--expect-file)
   │
   ├──► NẾU BẤT KỲ GATE NÀO FAIL ──► (4) SỬA TẬN GỐC & CHẠY LẠI (Fix-Until-Green Loop)
   │                                     - Đọc nguyên văn lỗi, chẩn đoán nguyên nhân gốc.
   │                                     - CẤM xóa test, CẤM nới lỏng assertion, CẤM bỏ qua lỗi.
   │                                     - Sửa code rồi quay lại (3) chạy lại TỪ ĐẦU toàn bộ Gate.
   │                                     - (Anti-Spinning: nếu cùng 1 lỗi fail ≥ 3 vòng liên tiếp,
   │                                        DỪNG báo cáo chẩn đoán cho người dùng, KHÔNG nhảy bước!)
   │
   ▼ (CHỈ KHI TẤT CẢ GATE == PASS & CÓ BẰNG CHỨNG)
(5) ĐÓNG BƯỚC & MỞ BƯỚC k+1 (Step Sign-Off)
    - Trích dẫn ngắn bằng chứng PASS (exit code, số test pass, metrics/output thực tế).
    - Cập nhật HANDOFF.md / ROADMAP.md (nếu hoàn thành mốc).
    - Lúc này mới được phép chuyển sang Bước k+1.
```

---

## 3. Cách sử dụng Script Cổng Kiểm thử (`run_step_gate.py`)

Script kiểm định đặt tại [scripts/run_step_gate.py](./scripts/run_step_gate.py), dùng thuần thư viện chuẩn Python (chạy được ngay trên cả Windows PC lẫn Raspberry Pi 5).

### Lệnh mẫu chạy cuối mỗi bước

```powershell
# Kiểm tra Gate A (cú pháp + kiến trúc + YAML) & Gate B (pytest bắt buộc có test)
python .agents/skills/dms-verified-build-loop/scripts/run_step_gate.py --step "Phase 2 - Geometry" --require-tests

# Kiểm tra đầy đủ Gate A + Gate B + Gate C (chạy thực thi thật & kiểm tra file log sinh ra)
python .agents/skills/dms-verified-build-loop/scripts/run_step_gate.py `
  --step "Phase 3 - Monotonic FSM & Replay" `
  --require-tests `
  --verify-cmd "python -m dms.app --config configs/dev_pc.yaml --smoke-test" `
  --expect-file "logs/smoke_events.jsonl"
```

### Ý nghĩa mã thoát (Exit Code)
- `Exit 0` → **ALL GATES PASSED**: Đủ điều kiện đóng bước hiện tại và chuyển sang bước kế tiếp.
- `Exit 1` → **GATE FAILED**: **Bắt buộc ở lại bước hiện tại**, đọc mục `FAILED GATES` trong kết quả, sửa tận gốc và chạy lại cho đến khi `Exit 0`.

---

## 4. Bản đồ Cổng Kiểm thử Khóa Bước theo Lộ trình `DA_1` (PC-First → RPi 5)

| Bước / Giai đoạn | Bắt buộc phải chứng minh ĐÚNG trước khi sang bước tiếp | Lệnh / Bằng chứng bắt buộc |
|---|---|---|
| **Phase 0** *(Môi trường PC & Config)* | `venv` import được `cv2`, `numpy`, `yaml`, `pytest`; config `dev_pc.yaml` nạp sạch không lỗi | `run_step_gate.py` + `python -c "import cv2, numpy, yaml"` + tải được model `.task` kèm SHA256 |
| **Phase 1–2A** *(Capture & Perception)* | Đọc được frame từ webcam/video có `monotonic_sec`; `BaseFaceAnalyzer` trả về đúng số lượng landmark trên ảnh mẫu | `pytest tests/test_capture.py tests/test_perception.py` + smoke run in ra số landmark hợp lệ |
| **Phase 2B** *(Geometry: EAR/MAR/PnP)* | Mắt mở > mắt nhắm (`EAR`), miệng khép < ngáp (`MAR`), quay đầu trái/phải/cúi đúng dấu `Yaw/Pitch`, không sinh `NaN` | `pytest tests/test_geometry.py` (gồm các ca biên) + chạy thử trên clip mẫu |
| **Phase 3A** *(Auto-Calibration)* | Lọc được chớp mắt (outlier) bằng Median/MAD; sinh ngưỡng thích ứng trong biên hợp lệ; fallback an toàn khi thiếu mẫu | `pytest tests/test_calibration.py` (test kính/chớp mắt/timeout) |
| **Phase 3B** *(Monotonic FSM & Logger)* | Chớp mắt 0.3s không báo; nhắm mắt 1.6s ở **10 FPS lẫn 30 FPS đều báo đúng tại ~1.5s** (`FakeClock`); sinh file JSONL đúng schema có `"adas_context": null` | `pytest tests/test_fsm.py` + kiểm tra file `.jsonl` sinh thật qua `--expect-file` |
| **Phase 4** *(Replay Eval & Ablation PC)* | `manifest.csv` **0 rò rỉ** `subject_id` giữa `val`/`test`; `eval_replay.py` xuất đủ `Event Recall`, `FPR/giờ`, `Detection Latency` cho 3 cấu hình Ablation | `pytest tests/test_replay_eval.py` + file kết quả trong `benchmarks/results/` |
| **Phase 5** *(Port sang RPi 5 + NoIR/IR)* | `vcgencmd get_throttled == 0x0`; Camera NoIR chạy ổn định ≥ 25 FPS ngày & đêm IR; toàn bộ `pytest` pass trực tiếp trên ARM64 | `benchmarks/env/board_info.txt` + `run_step_gate.py` chạy trực tiếp trên RPi 5 |
| **Phase 6** *(Benchmark cuối & Demo)* | Benchmark ≥ 180s đủ `p50/p95`, nhiệt độ, `get_throttled == 0x0`; 100% số liệu trong báo cáo khớp file `benchmarks/results/`; demo chạy offline hoàn toàn | `scripts/run_benchmark.py` + `scripts/run_demo.sh` (tắt Wi-Fi) |

---

## 5. Quy tắc Chống Gian lận Kiểm thử (Anti-Gaming Rules)

Để tránh bẫy *"AI sửa test cho xanh thay vì sửa code"*:
1. **Không bao giờ xóa hoặc `skip` một test đang fail** trừ khi yêu cầu bài toán thay đổi rõ ràng và được người dùng đồng ý.
2. **Không nới lỏng ngưỡng kỳ vọng trong test** (ví dụ tăng sai số hoặc hạ ngưỡng kiểm tra) để che giấu lỗi thuật toán.
3. **Không dùng mock để thay thế cho Gate C (Runtime Proof):** Gate B được dùng `FakeClock`/fixture giả lập, nhưng Gate C phải chạy pipeline thật ít nhất trên dữ liệu đầu vào thật (video/ảnh/JSONL thật).
4. **Học từ mỗi lỗi sửa được:** Nếu lỗi xảy ra trong lúc chạy thực tế (Gate C) mà Gate B không bắt được → **bổ sung ngay 1 test vào Gate B** để khóa vĩnh viễn lỗ hổng đó (đúng tinh thần Lauren Tan).
