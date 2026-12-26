---
name: dms-dataset-collection-labeling
description: >-
  Chuẩn bị, thu thập, tổ chức và gán nhãn dữ liệu thử nghiệm cho hệ thống DMS (kết hợp bộ công khai
  DMD, YawDD và video tự quay người Việt Nam): mẫu đồng thuận dữ liệu cá nhân, kịch bản quay phân tầng
  (ngày/đêm IR 850nm, kính cận/kính râm, liếc gương thật vs mất tập trung, ngáp vs nói chuyện),
  định dạng nhãn sự kiện theo timestamp, chia tập subject/session-disjoint và đánh giá bằng video replay.
  Dùng khi xây dựng bộ dữ liệu kiểm thử hoặc viết script đánh giá định lượng Event Recall và FPR/giờ.
---

# Quy trình Chuẩn bị, Tự quay & Gán nhãn Dữ liệu DMS

> Liên kết bắt buộc: luôn tuân thủ quy tắc chống rò rỉ dữ liệu và chỉ số sự kiện trong skill `dms-adas-event-validation`.

## 1. Đạo đức & Bảo mật dữ liệu khuôn mặt (Nghị định 13/2023/NĐ-CP)

- Mọi tình nguyện viên tham gia tự quay phải biết rõ mục đích nghiên cứu Đồ án 1 (UIT) và ký/xác nhận đồng thuận (`data/metadata/consent_log.md`).
- **Tuyệt đối không commit video/ảnh mặt thô lên GitHub hoặc chia sẻ công khai.** Toàn bộ `data/raw/` và `data/processed/` phải nằm trong `.gitignore`.
- Đặt mã định danh ẩn danh cho từng người tham gia: `S01`, `S02`, ..., `S10` (không đặt tên file bằng họ tên thật).

## 2. Kết hợp Dữ liệu Công khai & Tự quay người Việt

| Nguồn | Vai trò trong Đồ án 1 | Lưu ý sử dụng |
|---|---|---|
| **YawDD** | Kiểm chứng thuật toán ngáp (`MAR`) và phân biệt nói chuyện vs ngáp | Tách theo ID người trong tập, không trộn frame giữa train/val/test |
| **DMD (Driver Monitoring Dataset)** | Kiểm chứng chuẩn quốc tế cho nhắm mắt, ngáp, quay đầu, ánh sáng RGB & IR | Chỉ lấy các clip có nhãn sự kiện rõ ràng để làm đối chứng |
| **VN-DMS-Self (Tự quay người Việt)** | **Tập kiểm thử trọng tâm** chứng minh hiệu quả của Auto-Calibration & IR 850nm trên tài xế Việt | Quay trực tiếp bằng chính Camera NoIR + IR 850nm của Raspberry Pi 5 để khớp domain thực tế |

## 3. Kịch bản tự quay bắt buộc (VN-DMS-Self)

Khuyến nghị tối thiểu **5–8 tình nguyện viên** (`S01..S08`), mỗi người quay các phiên độc lập (`session`) dài **3–5 phút/phiên**, tổng thời lượng đủ để quy đổi **FPR/giờ** đáng tin cậy (khuyến nghị tổng ≥ 60–120 phút video kiểm thử, trong đó phần lớn là lái bình thường + tình huống dễ gây báo nhầm):

### Nhóm A — Kịch bản lái bình thường & gây nhiễu (đo False Positive / FPR/giờ)
1. Nhìn thẳng lái bình thường, chớp mắt tự nhiên (150–300 ms).
2. **Liếc gương chiếu hậu / quan sát xe máy bên hông** ngắn 1.0–1.5 giây rồi quay lại trục lái.
3. **Nói chuyện, cười, ho nhẹ** (kiểm tra hệ thống không báo nhầm thành ngáp).
4. **Đeo kính cận / kính râm**, thay đổi góc ngồi (cao/thấp).
5. **Điều kiện ánh sáng:** Ban ngày đủ sáng, ngược sáng/chói nhẹ, và **phòng tối/ban đêm bật đèn IR 850nm**.

### Nhóm B — Kịch bản sự kiện nguy hiểm có kiểm soát (đo Event Recall & Detection Latency)
1. **Nhắm mắt kéo dài (microsleep mô phỏng):** 2.0–3.0 giây, lặp 3–5 lần/phiên (cách nhau ≥ 15 giây).
2. **Ngáp dài thật:** mở miệng rõ 2.5–4.0 giây, lặp 3–5 lần/phiên.
3. **Quay đầu / cúi đầu nhìn điện thoại kéo dài:** giữ góc lệch rõ ràng 3.0–4.0 giây, lặp 3–5 lần/phiên.

*(Lưu ý an toàn: Quay trong phòng mô phỏng tư thế ghế lái hoặc xe đang đỗ an toàn, tuyệt đối không diễn nhắm mắt khi xe đang lưu thông ngoài đường).*

## 4. Định dạng Manifest & Nhãn Sự kiện chuẩn

### 4.1. File `data/metadata/manifest.csv`
```csv
clip_id,subject_id,session_id,split,lighting,glasses,duration_sec,fps,video_relpath,annotation_relpath
VN_S01_01,S01,20270210_day,val,day,none,240.0,30,raw/vn_self/VN_S01_01.mp4,annotations/VN_S01_01.csv
VN_S05_02,S05,20270215_ir,test,ir_night,prescription,300.0,30,raw/vn_self/VN_S05_02.mp4,annotations/VN_S05_02.csv
```

**Quy tắc khóa split:** Toàn bộ clip của một `subject_id` chỉ được nằm trong đúng **1 tập** (`val` để chỉnh ngưỡng HOẶC `test` để báo cáo cuối). Không bao giờ để cùng `subject_id` xuất hiện ở cả `val` và `test`.

### 4.2. File nhãn sự kiện `data/annotations/<clip_id>.csv`
Gán nhãn theo khoảng thời gian giây thực tế (không gán từng frame đơn lẻ):

```csv
event_id,event_type,start_sec,end_sec,notes
1,CALIBRATION,0.0,10.0,Neutral baseline driving posture
2,DROWSY_EYE,45.2,47.8,Simulated eyes closed 2.6s
3,YAWN,92.0,95.1,Full yawn
4,DISTRACTION_HEAD,140.5,144.0,Look down at phone
```

Các `event_type` chuẩn: `CALIBRATION`, `DROWSY_EYE`, `YAWN`, `DISTRACTION_HEAD`, `HARD_NEGATIVE_MIRROR`, `HARD_NEGATIVE_TALK`.

## 5. Quy tắc khớp sự kiện khi chấm điểm (Offline Replay Evaluation)

Khi chạy pipeline DMS trên video replay để đánh giá định lượng:
- **True Positive (TP):** Hệ thống phát cảnh báo cùng `event_type` nằm trong khoảng `[start_sec, end_sec + tolerance_sec]` (ví dụ `tolerance_sec = 1.5s`).
- **Detection Latency:** `t_alert - start_sec` (đo bằng giây/ms trên các ca TP).
- **False Positive (FP):** Cảnh báo phát ra ngoài mọi khoảng ground-truth hợp lệ (gộp các cảnh báo trùng lặp liên tiếp trong cửa sổ cooldown thành 1 sự kiện FP theo quy ước rõ ràng và ghi chú trong báo cáo).
- **FPR/giờ:** `total_FP / (total_valid_hours)`.
- Luôn xuất **bảng so sánh đối chứng (Ablation Study)** trên cùng tập `test`:
  1. Ngưỡng cứng + đếm frame (Baseline cũ).
  2. Ngưỡng cứng + `monotonic clock`.
  3. **Auto-Calibration + `monotonic clock` + Hysteresis (Hệ thống đề xuất).**
