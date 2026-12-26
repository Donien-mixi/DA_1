# Hướng dẫn Tổ chức Dữ liệu & Tải Tập Công khai (`YawDD`, `DMD`, `VN-DMS-Self`)

## 1. Quy tắc Bắt buộc (Chống rò rỉ dữ liệu)
- Toàn bộ clip của cùng một `subject_id` chỉ được nằm trong **1 tập duy nhất** (`val` hoặc `test`).
- Luôn chạy kiểm tra trước mọi thực nghiệm:
  ```powershell
  .\.venv\Scripts\python.exe scripts\validate_manifest.py --manifest data/metadata/manifest.csv
  ```

## 2. Nguồn Tải Dữ liệu Công khai (Cần đăng nhập/đăng ký thủ công)
1. **YawDD (Yawning Detection Dataset — Abtahi et al., ACM MMSys 2014):**
   - Nguồn chính thức: IEEE DataPort (`https://ieee-dataport.org/open-access/yawdd-yawning-detection-dataset`) hoặc bản mirror trên Kaggle (`yawdd`).
   - Đặt vào: `data/raw/yawdd/` (đã nằm trong `.gitignore`).
   - Vai trò: Kiểm thử phân biệt **Ngáp thật (`YAWN`)** vs **Nói chuyện (`HARD_NEGATIVE_TALK`)**.
2. **DMD (Driver Monitoring Dataset — Vicomtech / Ortega et al., ECCV 2020):**
   - Nguồn chính thức: `https://dmd.vicomtech.org/` *(yêu cầu điền form học thuật UIT để nhận link tải)*.
   - Đặt vào: `data/raw/dmd/` (đã nằm trong `.gitignore`).
   - Vai trò: Đối chứng quốc tế cả kênh RGB (ngày) lẫn IR (ban đêm).
3. **VN-DMS-Self (Tự quay người Việt bằng webcam PC & Camera NoIR RPi 5):**
   - Ghi bằng lệnh: `.\.venv\Scripts\python.exe scripts\record_dataset.py --subject S01 --lighting day --glasses none`
   - Đặt vào: `data/raw/vn_self/` và ghi đồng thuận tại `data/metadata/consent_log.md`.

## 3. Bộ Kiểm chuẩn Tổng hợp Sẵn có (`manifest_synthetic.csv`)
Để kiểm thử tức thời toàn bộ pipeline đánh giá, Ablation Study và tính toán `Event Recall` / `FPR/giờ` mà không cần chờ tải dataset nặng, chạy:
```powershell
.\.venv\Scripts\python.exe scripts\generate_synthetic_eval.py
.\.venv\Scripts\python.exe scripts\eval_replay.py --config configs/evaluation.yaml
```
