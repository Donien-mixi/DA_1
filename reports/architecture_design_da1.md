# Thiết kế Kiến trúc & Cơ sở Khoa học Giải thuật DMS (Đồ án 1 — `DA_1`)

- **Đề tài:** Xây dựng hệ thống giám sát tài xế tại biên trên Raspberry Pi 5 hướng tới kết hợp hỗ trợ lái xe ADAS
- **Cán bộ hướng dẫn:** ThS. Phan Đình Duy (Khoa KTMT – UIT)
- **Sinh viên thực hiện:** Trịnh Đông Nhiên (`24521271`) · Ông Trí Nguyên (`24521201`)
- **Mục tiêu phần cứng triển khai cuối:** Raspberry Pi 5 (4GB RAM, thuần CPU Cortex-A76) + Camera NoIR + đèn IR 850nm *(hoạt động 100% offline)*

---

## 1. Khảo sát & Khoảng trống Kỹ thuật (Nền tảng Chương 1)

| Nhóm giải pháp | Ví dụ tiêu biểu | Hạn chế khi vận hành thực tế tại Việt Nam | Hướng giải quyết trong `DA_1` |
|---|---|---|---|
| **Camera AI DMS/ADAS trong nước** | BA GPS, Vietmap TS-5K/S770, Navicom CT05G, Adsun TMS-CAM4A | Ngưỡng cảnh báo tĩnh; báo nhầm liên tục khi tài xế liếc gương canh xe máy, đeo kính cận/râm hoặc chạy đêm; một số dòng phụ thuộc nền tảng truyền 4G | Tự hiệu chuẩn theo từng tài xế (`Per-Subject Auto-Calibration`), bù góc đầu cho mắt, đo bằng `time.monotonic()`, chạy 100% offline |
| **Giải pháp doanh nghiệp quốc tế** | Mobileye, Samsara, Lytx, Streamax | Chi phí thiết bị & phí thuê bao cloud hằng tháng cao; thiếu tối ưu cho thể trạng/thói quen giao thông hỗn hợp VN | Chạy tại biên trên phần cứng phổ thông Raspberry Pi 5 (4GB), không phí cloud, lưu log JSONL cục bộ bảo vệ riêng tư |

---

## 2. Cơ sở Khoa học & Các Cải tiến Sáng tạo của `DA_1` (Nền tảng Chương 2–3)

### 2.1. Engine Trích xuất Điểm mốc tối ưu cho CPU Raspberry Pi 5
- **Lựa chọn chính:** **MediaPipe Face Landmarker (`face_landmarker.task`, Tasks API, float16, ~3.7 MB)** với `num_faces=1`, tắt `output_face_blendshapes=False` và `output_facial_transformation_matrixes=False` để giảm tải CPU Cortex-A76.
  - *Cơ sở thực nghiệm cộng đồng RPi 5:* Đạt ~15–25 FPS tại `640×480` và có thể lên ~20–30 FPS khi downscale khung hình suy luận về `384px` (vẫn quy đổi landmark chuẩn hóa `[0, 1]` về tọa độ gốc).
  - *Tối ưu cho Camera NoIR + IR 850nm:* Bổ sung bước tiền xử lý tùy chọn **CLAHE** (*Contrast Limited Adaptive Histogram Equalization*) trên kênh độ sáng (Y/L) giúp ổn định độ tương phản khi chuyển tiếp ngày ↔ đêm IR.
- **Tách lớp trừu tượng `BaseFaceAnalyzer`:** Cho phép thay thế backend sang `YuNet + PIPNet-98 ONNX` (chạy qua `onnxruntime` CPU) bằng 1 dòng cấu hình YAML mà không sửa bất kỳ logic hình học, calibration hay FSM nào.

### 2.2. Hình học Khuôn mặt & 2 Cải tiến Sáng tạo Giảm Báo nhầm

1. **Nhắm mắt kéo dài — `EAR` (*Soukupová & Čech, CVWW 2016*) & `PERCLOS` (*Wierwille et al., NHTSA P80*):**
   $$\text{EAR} = \frac{\|p_2 - p_6\| + \|p_3 - p_5\|}{2 \cdot \|p_1 - p_4\|}$$
   - **Cải tiến #1 — Pose-Aware Eye Fusion (Bù co ngắn phối cảnh khi liếc gương):**
     Trong giao thông hỗn hợp Việt Nam, tài xế thường xuyên liếc gương chiếu hậu 1–2 giây để quan sát xe máy bên hông. Khi góc quay đầu $|\Delta\text{Yaw}| > 12^\circ$, con mắt ở phía xa bị co ngắn phối cảnh 2D khiến `EAR` trung bình giảm giả và gây báo buồn ngủ oan. Hệ thống áp dụng:
     - Với $|\Delta\text{Yaw}| \in [12^\circ, 26^\circ]$: dịch chuyển trọng số về phía con mắt gần camera hơn (tránh kéo tụt `EAR` bởi mắt bị khuất một phần).
     - Với $|\Delta\text{Yaw}| > 26^\circ$: tạm đình chỉ kích hoạt nhắm mắt (`eye_metrics_valid = False`) và chuyển quyền theo dõi sang bộ phát hiện mất tập trung hướng đầu (`DISTRACTION_HEAD`).
   - **PERCLOS thời gian thực (Time-Weighted P80):** Tích lũy tỷ lệ thời gian mắt nhắm trong cửa sổ trượt 60 giây dựa trên `dt` từ `time.monotonic()`, hoàn toàn bất biến khi FPS trên board dao động.

2. **Ngáp — `MAR` (*Abtahi et al., YawDD*) với Bộ lọc Phân biệt Ngáp vs Nói chuyện:**
   $$\text{MAR} = \frac{\|m_{81}-m_{178}\| + \|m_{13}-m_{14}\| + \|m_{311}-m_{402}\|}{3 \cdot \|m_{78}-m_{308}\|}$$
   - *(Chuẩn hóa thuật ngữ từ ký hiệu rút gọn "YAW" trong đề cương sang `MAR` để tách bạch với góc quay đầu `Yaw`).*
   - **Cải tiến #2 — Phân biệt Ngáp thật vs Nói chuyện (Temporal Envelope & Oscillation Guard):**
     Nói chuyện tạo ra chuỗi đỉnh `MAR` đóng/mở liên tục với độ lệch chuẩn cục bộ cao và tỷ lệ duy trì mở miệng thấp, trong khi ngáp thật tạo ra "cao nguyên mở miệng" trơn kéo dài ≥ 2.0 giây. FSM kết hợp đồng thời 3 điều kiện: thời lượng duy trì liên tục (`duration ≥ 2.0s`), tỷ lệ khung hình vượt ngưỡng thoát (`continuity ≥ 0.85`), và độ dao động cục bộ ổn định (`std(MAR) ≤ 0.14`).

3. **Hướng đầu mất tập trung — `Head Pose (Pitch/Yaw/Roll)` + Bộ lọc `1€ Filter` (*Casiez et al., CHI 2012*):**
   - Ước lượng từ 6 điểm mốc chuẩn MediaPipe `(1, 152, 33, 263, 61, 291)` qua `cv2.solvePnP` + `cv2.RQDecomp3x3`.
   - Làm mượt bằng **One-Euro Filter**: tự động hạ tần số cắt khi đầu đứng yên (triệt rung lắc cabin xe tải/xe khách) và nâng tần số cắt khi tài xế quay đầu nhanh (tránh độ trễ đuôi gây báo muộn hoặc giữ cảnh báo oan sau khi đã quay lại nhìn đường).

### 2.3. Tự hiệu chuẩn theo từng Tài xế (*Per-Subject Auto-Calibration*)
- Thu mẫu tư thế nhìn thẳng trong `8.0s` đầu tiên (`|\text{Yaw}| \le 18^\circ, |\text{Pitch}| \le 18^\circ$).
- **Bộ ước lượng kháng chớp mắt (Blink-Immune Estimator):** Cắt bỏ 15% giá trị `EAR` thấp nhất (loại chớp mắt tự nhiên 150–300 ms), lấy **Median** làm `ear_baseline`, `mar_baseline`, `yaw_baseline`, `pitch_baseline` và tính `MAD` để đánh giá độ ổn định.
- Ngưỡng thích ứng có giới hạn vật lý an toàn (`clamp`) và cơ chế **Fallback** tự động khi hết `timeout_sec = 15s` mà không đủ mẫu (ví dụ tài xế đeo kính râm tối che hoàn toàn mắt).

### 2.4. Bộ lọc Trạng thái Thời gian thực (*Monotonic Event FSM*) & Hợp đồng mở rộng ADAS
- Sử dụng đồng hồ đơn điệu `time.monotonic()` (cho phép inject `FakeClock` trong `pytest`).
- Cơ chế 2 ngưỡng vào/ra (**Hysteresis**), **Cooldown** chống spam âm thanh, và **Face-Lost Grace Period** (`< 0.5s` giữ nguyên bộ đếm; `≥ 3.0s` phát cảnh báo `FACE_OCCLUDED_OR_LOST` riêng).
- **Hợp đồng log sự kiện JSONL v1.0** luôn chứa trường `"adas_context": null`, đảm bảo sang Đồ án 2 có thể gắn thêm camera ADAS + bộ *Context-Aware Risk Fusion* mà không cần viết lại lõi `src/dms/`.

---

## 3. Tài liệu Tham khảo Chính

1. T. Soukupová and J. Čech, *"Real-Time Eye Blink Detection using Facial Landmarks,"* 21st Computer Vision Winter Workshop (CVWW), 2016.
2. W. W. Wierwille et al., *"Research on Vehicle-Based Driver Status/Performance Monitoring (PERCLOS P80),"* NHTSA Final Report DOT HS 808 247, 1994–1996.
3. S. Abtahi, M. Omidyeganeh, S. Shirmohammadi, and B. Hariri, *"YawDD: A Yawning Detection Dataset,"* ACM Multimedia Systems Conference (MMSys), 2014.
4. G. Casiez, N. Roussel, and D. Vogel, *"1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems,"* ACM CHI, 2012.
5. J. D. Ortega et al., *"DMD: A Large-Scale Multi-Modal Driver Monitoring Dataset for Attention and Alertness Analysis,"* ECCV Workshops (Vicomtech), 2020.
6. C. Lugaresi et al., *"MediaPipe: A Framework for Building Perception Pipelines,"* arXiv:1906.08172, Google Research, 2019 (Tasks API Face Landmarker).
