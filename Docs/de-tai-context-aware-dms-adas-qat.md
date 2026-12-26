# Đề tài đã chốt: Hệ thống Giám sát Tài xế Hiểu Ngữ cảnh kết hợp ADAS (Context-Aware DMS + ADAS Fusion & QAT tại biên) cho Giao thông & Vận tải Việt Nam

Ngày cập nhật: 2026-12-07.  
Định hướng lộ trình: **Đồ án 1 → Đồ án 2 → Khóa luận tốt nghiệp** (Khoa Kỹ thuật Máy tính — UIT).  
Giảng viên hướng dẫn mục tiêu: **ThS. Phan Đình Duy (`duypd@uit.edu.vn`)**.  
Phần cứng hiện có: **Raspberry Pi 5 (4GB RAM)** (Mốc 2–3 nâng cấp **AI HAT+ Hailo-8 26 TOPS** hoặc **Jetson Orin Nano 8GB**).

---

## 1. Vấn đề thực tế tại Việt Nam là gì? (Vì sao đề tài này đáng làm?)

Tại Việt Nam, **Luật Trật tự, an toàn giao thông đường bộ năm 2024** (có hiệu lực từ **01/01/2025**) cùng các văn bản hướng dẫn (**Nghị định 151/2024/NĐ-CP**, **Nghị định 158/2024/NĐ-CP**, **Nghị định 168/2024/NĐ-CP** và Quy chuẩn kỹ thuật quốc gia **QCVN 06:2024/BCA** kèm **Thông tư 62/2024/TT-BCA**) bắt buộc xe ô tô kinh doanh vận tải (xe khách, xe tải, đầu kéo, cứu thương, vận tải nội bộ...) lắp thiết bị giám sát hành trình và thiết bị ghi nhận hình ảnh người lái xe, đồng thời xử phạt rất nặng (phạt tiền + trừ điểm GPLX) nếu thiếu thiết bị hoặc gián đoạn dữ liệu.

Tuy nhiên, khi các dòng camera AI DMS/ADAS thương mại (như BA GPS, Vietmap, Navicom, Adsun...) đi vào vận hành trên **xe tải, xe khách đường dài tại Việt Nam**, cộng đồng tài xế và nhà xe (trên **Otofun, Voz, Tinh tế**) phản ánh gay gắt 3 nỗi đau đặc thù ở Việt Nam:

1. **Báo nhầm liên tục vì AI không hiểu giao thông hỗn hợp Việt Nam:**
   - Giao thông đô thị và quốc lộ Việt Nam có mật độ **xe máy cực cao luồn lách, tạt đầu sát hông xe tải/xe khách**, vạch kẻ đường nhiều đoạn mờ hoặc bị xe máy che khuất, mặt đường gồ ghề rung lắc.
   - Tài xế Việt phải liên tục **liếc gương chiếu hậu 2–3 giây** để canh xe máy bên hông hoặc quan sát ngã tư đông đúc; cộng thêm thói quen **đeo kính cận/kính râm chống nắng gắt, áo tối màu** → các thuật toán DMS nhập ngoại/ngưỡng tĩnh đánh giá mặt tài xế trong "chân không", kêu **"tít tít"** liên hồi như "tra tấn thính giác", làm tài xế ức chế và tìm cách chỉnh lệch góc cam hoặc che cam.
2. **Mất sóng 4G qua đèo/hầm và cước truyền ảnh:** Xe khách/xe tải chạy tuyến Bắc–Nam hoặc miền núi thường xuyên đi qua vùng lõm sóng 4G, làm gián đoạn truyền ảnh theo quy định và khiến chủ xe lo bị phạt nguội oan.
3. **Chi phí thiết bị cao & phụ thuộc phần cứng nhập khẩu:** Nhiều nhà xe nhỏ cần một giải pháp biên chạy cục bộ ổn định, giảm báo giả trước khi đồng bộ dữ liệu sự kiện về máy chủ doanh nghiệp.

👉 **Câu hỏi cốt lõi của đề tài:** *Làm sao xây một hệ thống DMS tại biên phù hợp thể trạng, thói quen và điều kiện ánh sáng của tài xế Việt Nam, biết kết hợp ngữ cảnh đường phố Việt Nam phía trước (làn đường, xe máy/ô tô tạt đầu) để triệt tiêu báo oan, đồng thời nén xuống INT8 bằng QAT để chạy mượt trên phần cứng giá hợp lý?*

---

## 2. Hệ thống hoạt động như thế nào?

Thay vì dùng một ngưỡng tĩnh cứng nhắc nhập từ nước ngoài (*"quay đầu > 3 giây = báo động"*), hệ thống hợp nhất **2 luồng thị giác song song** được tinh chỉnh cho **điều kiện đường phố và cabin tại Việt Nam**:

```text
[Camera 1: Cabin tài xế VN (NoIR + IR 850nm)]   [Camera 2: Hành trình đường VN]
   │                                                │
   ▼                                                ▼
Đo trạng thái tài xế (DMS):                     Phân tích ngữ cảnh đường VN (ADAS):
- Nhắm mắt kéo dài (EAR / PERCLOS)              - Lệch làn (LDW) dù vạch mờ/bị che
- Ngáp kéo dài (MAR)                            - Xe phía trước / xe máy tạt đầu
- Hướng đầu rời trục lái (Head Pose)              gần (ước lượng biến thiên bbox / TTC)
  (đã hiệu chuẩn theo từng người Việt)          - Biển báo giao thông Việt Nam (TSR)
   │                                                │
   └───────────────────────┬────────────────────────┘
                           ▼
               [Context-Aware Risk Fusion]
         (Tính rủi ro theo thời gian thực tại biên)
                           │
        ┌──────────────────┴──────────────────┐
        ▼                                     ▼
Đường thoáng, đúng làn, không có xe       Có xe máy tạt đầu / xe trước phanh gấp /
tạt đầu: Liếc gương 2–3s → KHÔNG BÁO      xe đang lệch làn: Nhìn xuống 1.0–1.5s
(Hết "tít tít" oan cho tài xế VN!)        → CẢNH BÁO TIẾNG VIỆT NGAY LẬP TỨC
```

### Các điểm thiết kế bám sát thực tế Việt Nam
- **Hiệu chuẩn theo từng tài xế Việt (Per-subject Calibration):** Lấy baseline độ mở mắt (`EAR`), miệng (`MAR`) và tư thế đầu trung tính trong 5–10 giây đầu khi lên ca, giúp thích nghi với khuôn mặt Á Đông, người đeo kính cận/kính râm và góc ghế ngồi khác nhau trên xe tải/xe khách.
- **Làm mượt theo thời gian thực (`monotonic clock`):** Đếm thời lượng bằng giây thực tế (ví dụ nhắm mắt ≥ 1.5 giây mới báo buồn ngủ) thay vì đếm frame, tránh sai lệch khi xe rung lắc hoặc FPS trên board thay đổi.
- **Định nghĩa thước đo thực chiến (`FPR/giờ` tại Event Recall ≥ 90%):** Đo trực tiếp xem trong 1 giờ lái xe qua đường phố/quốc lộ Việt Nam, hệ thống báo nhầm bao nhiêu lần ở mức bắt được tối thiểu 90% ca buồn ngủ/mất tập trung thật. Mục tiêu: **≤ 1.0 lần báo nhầm/giờ**.
- **Lưu đệm chống mất sóng 4G (Store-and-Forward):** Khi xe đi qua hầm/đèo mất sóng, Pi 5 lưu gói sự kiện cục bộ (kèm chuỗi hash chống sửa xóa) và tự đồng bộ bù khi có mạng lại, không đẩy video thô liên tục.

---

## 3. Chiều sâu học thuật & Độ khớp với ThS. Phan Đình Duy

1. **Khớp danh mục đề tài PDF (HK1 & HK2 năm học 2025–2026) của ThS. Phan Đình Duy:**
   - `#26`: *Nhận diện biển báo giao thông bằng các thuật toán máy học trên kit Raspberry hoặc Jetson Nano*
   - `#33`: *Ứng dụng các thuật toán máy học vào máy tính nhúng (edge computing)*
   - `#37`: *Hệ thống camera nhận dạng xe đi sai làn đường*
   - `#40`: *Xây dựng hệ thống Hỗ trợ Lái xe Nâng cao (ADAS - Advanced Driver Assistance Systems)*
   - `#41`: *Xây dựng hệ thống Cảnh báo lệch làn đường (LDW) / Hỗ trợ giữ làn (LKA)* *(khóa phạm vi ở cảnh báo LDW, không can thiệp vô-lăng xe thật)*.
2. **Khớp trực tiếp 2 công bố khoa học mới nhất của ThS. Phan Đình Duy:**
   - **RIVF 2025:** *Using Quantization Aware Training Technique to Enhance Performance of Deep Learning Model for ADAS System* (D. D. Phan et al.).
   - **Results in Engineering (2026):** *TwinMixing: A Shuffle-Aware Feature Interaction Model for Multi-Task Segmentation* (phân đoạn đồng thời vùng lái được + làn đường rất nhẹ).

### Vai trò của QAT (Quantization-Aware Training) cho bài toán tại Việt Nam
- Khi nén mô hình từ **FP32** sang **INT8** bằng **PTQ** thông thường, các chi tiết nhỏ và khó trên đường Việt Nam — như **xe máy đi xa ban đêm, biển báo nhỏ ven đường nhiều cây/biển quảng cáo, vạch làn mờ, mắt tài xế sau kính râm dưới đèn đường vàng** — bị tụt độ chính xác rất nhanh.
- Áp dụng **QAT (Quantization-Aware Training)** cho phép mô hình tự thích nghi với sai số INT8 ngay trong quá trình huấn luyện/fine-tune, giữ độ chính xác gần sát FP32 (**ΔmAP / ΔmIoU ≤ 1.5%**) nhưng vẫn chạy đạt tốc độ thời gian thực trên NPU biên.

---

## 4. Dữ liệu Việt Nam & Quy tắc chống rò rỉ (Data Leakage)

- **Dữ liệu Việt Nam làm nòng cốt (kết hợp Pre-train công khai):**
  - *Đường phố & biển báo Việt Nam:* **Zalo AI Traffic Sign Detection** (~4.500+ ảnh đường phố Việt Nam từ Google Street View), bộ **Traffic Signs của UIT** (Roboflow `uit-kkpfw` & `CS114.M11.Vietnam-traffic-sign-detection`), tập dữ liệu xe máy/giao thông hỗn hợp đô thị Việt Nam, kết hợp **video camera hành trình tự quay tại TP.HCM / Thủ Đức / Quốc lộ** (ngày, tối, mưa nhẹ, ngã tư đông xe máy). *(Tập `BDD100K` / `CULane` chỉ dùng để pre-train trọng số nền trước khi fine-tune sang dữ liệu đường Việt Nam).*
  - *Tài xế Việt Nam (DMS):* Dùng `DMD` / `YawDD` làm nền pre-train, nhưng **tập fine-tune và tập kiểm thử đánh giá cuối cùng phải là dữ liệu tự quay tài xế Việt Nam** (đa dạng người lái, có đeo kính cận/kính mát, khẩu trang, ánh sáng ban ngày chói qua kính lái và ánh sáng đèn IR ban đêm — có giấy đồng thuận bằng văn bản).
- **Quy tắc chống rò rỉ dữ liệu:**
  - Tuyệt đối **không cắt ngẫu nhiên khung hình từ cùng một clip** vào cả `train` và `test`.
  - Bắt buộc chia **subject-disjoint** (tách theo ID người lái Việt Nam) cho DMS và **route/session-disjoint** (tách theo cung đường & ngày quay tại TP.HCM/Quốc lộ) cho ADAS.
- **Đồng bộ 2 camera thực tế tại Việt Nam:** Tự quay đồng bộ 2 camera (1 hướng mặt người lái, 1 hướng đường phố TP.HCM/Thủ Đức có đồng bộ timestamp phần mềm) trên xe thử nghiệm có người lái đồng thuận, kết hợp kịch bản ghép bán tổng hợp cho các tình huống nguy hiểm không thể dàn dựng ngoài đường thật (như nhắm mắt 2 giây khi có xe cắt ngang).

---

## 5. Phần cứng theo từng mốc & Lưu ý kỹ thuật thực tế

| Mốc | Phần cứng cần dùng | Chi phí ước tính bổ sung | Lưu ý kỹ thuật tại Việt Nam |
|---|---|---|---|
| **Đồ án 1** | **Raspberry Pi 5 4GB** *(đã có)* + Nguồn chuẩn **5V/5A** + Quạt tản nhiệt chủ động + **Camera NoIR + đèn IR 850nm** | ~400k–700k VNĐ *(chưa cần mua AI HAT+)* | Chống rung & chịu nhiệt trong cabin nắng nóng Việt Nam (xe đậu/chạy trưa > 45°C trong cabin → bắt buộc có quạt + heatsink; nếu chạy lâu trên xe nên dùng SSD thay vì microSD). |
| **Đồ án 2 & KLTN** | Nâng cấp **AI HAT+ Hailo-8 (26 TOPS)** *(hoặc **Jetson Orin Nano 8GB**)* + thêm 1 camera góc rộng hướng đường | ~3.0–3.5 triệu (nếu mua Hailo-8 26T) | **Hailo-8L (13T)** không đủ thoải mái cho 2 luồng DMS + Multi-Task Segmentation. **Hailo DFC chạy trên PC x86_64**; không lấy nguồn 12V/24V xe tải cắm thẳng mà phải qua mạch hạ áp 5V/5A ổn định. |

---

## 6. Lộ trình 3 mốc liên thông (Mỗi mốc tự đứng được)

### Mốc 1 — Đồ án 1 (Đăng ký `#33 Edge Computing` hoặc trao đổi trực tiếp với ThS. Phan Đình Duy)
- **Mục tiêu:** Xây dựng hệ **DMS lõi thích ứng người Việt & giảm báo nhầm** trên **Raspberry Pi 5 4GB** (chưa cần AI HAT+).
- **Phạm vi làm:**
  - Phát hiện nhắm mắt kéo dài (EAR/PERCLOS), ngáp (MAR), lệch hướng đầu (Head Pose) có hiệu chuẩn theo từng người và làm mượt theo `monotonic clock`.
  - Kiểm thử trên tập tự thu người Việt Nam (có kính cận, kính râm, thiếu sáng/IR 850nm, chia tập `subject-disjoint`).
- **Chỉ số nghiệm thu:** **FPR/giờ ≤ 1.0** tại **Event Recall ≥ 90%**; báo cáo **FPS pipeline**, latency p50/p95, nhiệt độ (trong điều kiện phòng/cabin nóng) và `vcgencmd get_throttled = 0x0`.

### Mốc 2 — Đồ án 2 (Đăng ký `#40 ADAS` hoặc `#41 LDW` / `#26 Biển báo VN`)
- **Mục tiêu:** Mở rộng sang **Context-Aware DMS + ADAS Fusion cho giao thông hỗn hợp Việt Nam**, chạy tăng tốc trên **AI HAT+ Hailo-8 (26 TOPS)** hoặc **Jetson Orin Nano**.
- **Phạm vi làm:**
  - Camera thứ 2 nhận diện **vạch làn (LDW)**, **xe máy/ô tô tạt đầu phía trước (biến thiên bbox / TTC)** và (tùy chọn) **biển báo Việt Nam (`Zalo AI / UIT dataset`)**.
  - Xây bộ **Context-Aware Risk Fusion** và phát cảnh báo giọng nói tiếng Việt phân cấp (giảm báo oan khi liếc gương ở ngã tư thoáng, siết ngưỡng khi có xe máy cắt mặt hoặc lệch làn).
- **Chỉ số nghiệm thu:** Chứng minh **giảm ≥ 35–45% FPR/giờ** so với DMS đơn lẻ trên cung đường thử nghiệm tại Việt Nam; **FPS pipeline ≥ 20–25 FPS**, latency p95 ≤ 60 ms.

### Mốc 3 — Khóa luận tốt nghiệp *(kế thừa RIVF 2025 & TwinMixing 2026)*
- **Mục tiêu:** Đóng góp nghiên cứu về **lượng tử hóa QAT cho hệ đa luồng biên trên dữ liệu Việt Nam** kết hợp **AIoT chống mất sóng 4G theo tinh thần QCVN 06:2024/BCA**.
- **Phạm vi làm:**
  - So sánh công bằng **FP32 vs PTQ (3 chiến lược calibration: ngẫu nhiên, cân bằng lớp xe máy/biển báo nhỏ, theo điều kiện ngày/đêm nắng chói VN) vs QAT (INT8)** trên Hailo-8 / Jetson TensorRT, kèm cổng kiểm parity FP32–INT8.
  - Bổ sung lớp **AIoT Store-and-Forward + SQLite HMAC-SHA256**: khi xe mất sóng 4G qua vùng lõm sóng vẫn lưu toàn vẹn sự kiện và tự đồng bộ bù qua MQTT khi có mạng, không đẩy video mặt thô liên tục.
- **Chỉ số nghiệm thu:** **ΔmAP / ΔmIoU (QAT vs FP32) ≤ 1.5%** (vượt trội PTQ trên lớp xe máy nhỏ / vạch mờ / ban đêm VN); **0% mất sự kiện** khi giả lập mất mạng 30 phút; bảng benchmark đầy đủ **FPS/Watt**.

---

## 7. Ranh giới an toàn, pháp lý tại Việt Nam & Bẫy bắt buộc tránh

1. **Không thay thế thiết bị hợp quy QCVN 06:2024/BCA:** Thiết bị prototype trên Raspberry Pi 5 phục vụ nghiên cứu, đo đạc và hỗ trợ cảnh báo — không tuyên bố thay thế hộp đen hợp quy đã được Bộ Công an cấp chứng nhận hợp quy.
2. **Không can thiệp điều khiển xe thật:** Chỉ cảnh báo cục bộ bằng âm thanh/hình ảnh; tuyệt đối không can thiệp phanh hay vô-lăng xe thật.
3. **Tuân thủ Nghị định 13/2023/NĐ-CP về dữ liệu cá nhân:** Hình ảnh khuôn mặt tài xế là dữ liệu nhạy cảm; dữ liệu tự thu phải có sự đồng ý bằng văn bản, còn hệ thống vận hành chỉ lưu/đẩy gói sự kiện, không đẩy video thô lên cloud.
4. **Không lấy số liệu nước ngoài áp đặt cho Việt Nam:** Mọi kết luận về độ chính xác ADAS/DMS phải được chứng minh trên **video/kịch bản giao thông và tài xế Việt Nam**, không chỉ báo điểm trên `BDD100K` hay `YawDD` rồi suy ra chạy tốt ở TP.HCM.

---

## 8. Quyết định đã chốt

- **2026-12-07 — Hướng chủ đạo:** `đã chốt` — **Context-Aware DMS + ADAS Fusion & QAT tại biên cho giao thông và vận tải Việt Nam** (Đồ án 1 → Đồ án 2 → Khóa luận tốt nghiệp).
- **2026-12-07 — Giảng viên hướng dẫn mục tiêu:** `đã chốt` — **ThS. Phan Đình Duy (`duypd@uit.edu.vn`)**, Khoa KTMT – UIT.
- **2026-12-07 — Phần cứng Mốc 1:** `đã chốt` — **Raspberry Pi 5 4GB** (CPU, chưa cần AI HAT+) + Camera NoIR/IR 850nm.
- **2026-12-07 — Phần cứng Mốc 2–3:** `chưa chốt` — Chọn giữa **AI HAT+ Hailo-8 (26 TOPS)** hoặc **Jetson Orin Nano 8GB** (trao đổi với ThS. Phan Đình Duy).
- **2026-12-07 — Dữ liệu:** `đã chốt` — Pre-train công khai (`Zalo AI`, `UIT Traffic Signs`, `DMD/YawDD`), fine-tune và kiểm thử bắt buộc trên **dữ liệu đường phố & tài xế Việt Nam (có đồng thuận, tách người/cung đường)**.
