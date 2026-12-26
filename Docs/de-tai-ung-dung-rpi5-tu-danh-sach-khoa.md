# Đề tài ứng dụng chạy được trên Raspberry Pi 5, rút từ hai danh sách đề tài của Khoa KTMT

Ngày lập: 2026-12-09.  
Nguồn danh sách: [HK2 2025–2026](KTMT-Danh-sach-de-tai-Do-an-HK2-2025-2026-TB-SV-3%20(1).pdf) (83 đề tài) và [HK1 2025–2026](KTMT-Danh-sach-de-tai-do-an-1-2-hoc-ky-1-nam-hoc-2025-2026.pdf) (71 đề tài). Tổng 154 đề tài.  
Phần cứng: Pi 5 4GB, thêm AI HAT+ (Hailo-8L/8L 26T) khi cần.

## 1. Hai danh sách có gì

Đọc toàn bộ 154 đề tài, có thể chia thành bốn nhóm:

| Nhóm | Số lượng ước tính | Ví dụ | Chạy trên Pi 5? |
|---|---|---|---|
| Vi xử lý / RISC-V / FPGA / vi mạch | ~45 | RISC-V đa lõi, OoO, CGRA, mật mã hậu lượng tử, mô phỏng lượng tử | Không — cần FPGA/EDA |
| Vật liệu, cảm biến, y sinh, COMSOL | ~20 | Cảm biến khí, SLS, EEG, ECG, gluco không xâm lấn | Không — cần phòng thí nghiệm |
| Hệ thống nhúng / IoT / Pi / Jetson | ~35 | Gateway Raspberry Pi, edge computing, ADAS, LDW, điểm danh, smart home, camera sai làn, cân trạm, an toàn cẩu tháp | **Có** |
| Phần mềm, web, thuật toán thuần | ~50 | Blockchain IoT, IoT Agent, logistics, SCADA, mô phỏng | Một phần |

Trong nhóm thứ ba, các đề tài có nêu rõ Raspberry/Jetson/board nhúng:

- **HK2:** #20 (Gateway Raspberry Pi), #23 (chấm công bằng khuôn mặt trên board nhúng), #26–#29 (biển báo, SSD, YOLO, Mask-RCNN trên Raspberry/Jetson), #30 (smart mirror), #33 (edge computing), #34 (điểm danh), #35 (robot LiDAR), #37 (camera xe sai làn), #38 (AI trong IoT), #39 (smarthome), #40 (ADAS), #41 (LDW/LKA), #42 (ACC).
- **HK1:** #28 (lái xe ngủ gật), #30 (thiết bị cân chỉnh robot dùng Pi + LCD), #31 (chất lượng thực phẩm trong tủ lạnh, có Pi), #39–#52 (14 đề tài của ThS. Phan Đình Duy), #53–#56 (ảnh y khoa, segmentation, VLM, multimodal trên Raspberry/Jetson/KV260).

Điểm quan trọng: **danh sách đã có rất nhiều đề tài “AI trên Pi” nhưng phần lớn dừng ở mức “chạy được mô hình”**. Khoảng trống không phải là thêm một mô hình, mà là **gắn mô hình vào một quy trình có người trả tiền và có chỉ số**.

## 2. Bộ lọc đã dùng

Một đề tài chỉ được đưa vào danh sách dưới đây nếu qua cả năm cửa:

1. **Có nỗi đau trả tiền được** — không phải “hay về kỹ thuật”.
2. **Chạy được trên Pi 5 4GB** — phần lõi không phụ thuộc GPU rời.
3. **Đo được trong một học kỳ** — có chỉ số, có dữ liệu lấy được.
4. **Pháp lý và đạo đức chấp nhận được** — không điều khiển xe, không thử trẻ thật, không chẩn đoán bệnh.
5. **Liên thông được ba mốc** — Đồ án 1 → Đồ án 2 → Khóa luận, không phải ba đề tài rời.

## 3. Mười đề tài ứng dụng, xếp theo độ khả thi

### A1. Camera AI giám sát tài xế cho xe khách/xe tải Việt Nam

**Bám đề tài:** HK2 #28 (YOLO trên Raspberry), #40 (ADAS), HK1 #28 (lái xe ngủ gật).

**Nỗi đau thật.** Tài xế đội xe bị cảnh cáo vì “nhìn ra ngoài 3 giây”; hệ AI bắt cả chỉnh mũ, đeo kính râm, nói chuyện với người ngồi cạnh; có người bị đuổi sau một lần ngáp dù video cho thấy hai tay trên vô-lăng. Nguồn: [r/Truckers — AI inward cameras](https://www.reddit.com/r/Truckers/comments/1nx5khk/my_company_has_ai_inward_facing_cameras/), [AI driver cameras](https://www.reddit.com/r/Truckers/comments/1c26qfr/how_many_of_you_have_ai_enabled_driver_facing/). Đây là báo nhầm mức sự kiện, không phải lỗi nhận người.

**Sản phẩm trên Pi 5.** Một camera IR 850 nm, phát hiện nhắm mắt kéo dài, ngáp, tư thế đầu; hiệu chuẩn theo từng tài xế; bộ lọc thời gian; cảnh báo tiếng Việt; nhật ký sự kiện. Mốc 2 thêm Hailo-8L và một ngữ cảnh đường (xe phía trước/tạt đầu).

**Chỉ số.** FPR/giờ ở recall ≥90%; FPS pipeline; latency p50/p95; nhiệt; `vcgencmd get_throttled`.

**Đã có gì.** Seeing Machines, Smart Eye, Cipia, Samsara, Lytx, Motive; trong nước có BA GPS, Vietmap, Navicom, Adsun. Không mới về thuật toán.

**Còn trống.** Chưa ai công bố **FPR/giờ trên đường Việt Nam** cho một hệ mở, và chưa ai chứng minh ngữ cảnh giao thông hỗn hợp làm giảm báo nhầm bao nhiêu.

**Rủi ro.** Quay mặt tài xế cần đồng thuận; “ngữ cảnh Việt Nam” phải được chứng minh chứ không được khẳng định.

**Ba mốc.** M1 DMS lõi trên Pi 5 CPU; M2 thêm Hailo + một ngữ cảnh; M3 đo FPR ngoài hiện trường + kiến trúc sự kiện.

---

### A2. Trạm cân thông minh chống gian lận xe quá tải

**Bám đề tài:** HK2 #43 (Trương Văn Cương — “hệ thống giám sát xe ra vào trạm cân”, có nhận dạng biển số, OCR trọng lượng, ước lượng dung tích thùng, phát hiện gian lận).

**Nỗi đau thật.** Xe quá tải làm hỏng đường và gây tai nạn; trạm cân bị lách bằng cách vào nhưng không cân, cân sai quy trình, hoặc che biển số. Đây là vấn đề được báo chí Việt Nam phản ánh nhiều năm (chưa lấy được số liệu chính thức trong phiên này — phải xin từ Cục Đường bộ hoặc Sở GTVT).

**Nghiên cứu đỡ lưng.** Cân động (weigh-in-motion) có sai số vì xe rung; một nghiên cứu Sensors 2024 dùng **camera bắt dao động bánh xe** để bù sai số cân ([PMC11678939](https://europepmc.org/articles/PMC11678939)). Một nghiên cứu Sensors 2026 dùng **depth map** phát hiện thay đổi tải trọng thùng ([PMC13611111](https://europepmc.org/articles/PMC13611111)). Tức là hướng “camera + cân” đã có cơ sở học thuật, không phải ý tưởng viển vông.

**Sản phẩm trên Pi 5.** Camera nhìn làn cân + cân điện tử (đọc qua RS-232/Modbus) + ALPR + kiểm tra chéo: biển số ↔ trọng lượng ↔ số trục ↔ ảnh thùng. Phát hiện bất thường: xe vào không cân, cân hai lần, biển bị che, tải vượt ngưỡng. Chạy tại biên, chỉ gửi sự kiện.

**Chỉ số.** Tỷ lệ đọc đúng biển số; tỷ lệ phát hiện gian lận trên kịch bản dàn dựng; thời gian từ lúc xe vào đến khi có kết luận; FPS; độ trễ đọc cân.

**Đã có gì.** Cân điện tử và camera giám sát đã có ở nhiều trạm; nhưng phần “kiểm tra chéo tự động” thường chưa có.

**Còn trống.** Một hệ **giá rẻ, lắp thêm được vào trạm đã có**, phát hiện gian lận quy trình chứ không chỉ đọc số cân.

**Rủi ro.** Phải có trạm thật hoặc mô hình thu nhỏ; dữ liệu biển số là dữ liệu cá nhân; kết luận gian lận phải do người xem lại.

**Ba mốc.** M1 ALPR + đọc cân trên Pi; M2 kiểm tra chéo + phát hiện bất thường; M3 đo trên trạm thật hoặc bãi giả lập + nhật ký chống sửa.

---

### A3. Camera AI an toàn công trường: vùng nguy hiểm cẩu tháp và PPE

**Bám đề tài:** HK2 #47 (Cương — “giải pháp an toàn cẩu tháp”, camera + cảm biến, phát hiện người xâm nhập vùng nguy hiểm).

**Nỗi đau thật.** Tai nạn cẩu tháp và vật rơi là loại tai nạn chết người ở công trường; biện pháp hiện tại là hàng rào và người canh. Camera AI có thể cảnh báo khi người vào vùng quay.

**Nghiên cứu đỡ lưng.** Phát hiện PPE và thiết bị điện trong nhà máy thủy điện bằng YOLOv11s nhẹ (Sci Rep 2026, [PMC13276164](https://europepmc.org/articles/PMC13276164)); nhận diện an toàn làm việc trên cao bằng quan hệ không gian (Sci Rep 2025, [PMC12508432](https://europepmc.org/articles/PMC12508432)); phát hiện mũ bảo hộ bằng YOLOv8n nhẹ (Sensors 2025, [PMC12736895](https://europepmc.org/articles/PMC12736895)).

**Sản phẩm trên Pi 5.** Một camera nhìn vùng nguy hiểm; model nhận người + mũ + dây an toàn; vùng cấm vẽ tay trên ảnh; cảnh báo tại chỗ (còi/đèn) + ghi sự kiện. Hailo-8L đủ cho một luồng.

**Chỉ số.** Recall người vào vùng cấm; FPR mỗi ca; thời gian từ lúc vào vùng đến cảnh báo; FPS.

**Đã có gì.** Nhiều sản phẩm camera AI công trường; nhưng giá cao và cần cloud.

**Còn trống.** Hệ biên giá rẻ, cảnh báo cục bộ, không cloud, lắp được ở công trường nhỏ.

**Rủi ro.** Ánh sáng ngược, bụi, mưa; camera rung theo cẩu; phải có công trường hoặc mô hình để thử.

**Ba mốc.** M1 phát hiện người + PPE; M2 vùng cấm + cảnh báo; M3 đo ngoài trời + nhật ký.

---

### A4. Trạm kiểm tra chất lượng bằng thị giác cho nhà máy nhỏ

**Bám đề tài:** HK2 #33 (edge computing), #44 (Cương — đánh giá hiệu suất công nhân), #45 (chất lượng bể bùn).

**Nỗi đau thật.** Nhà máy nhỏ không đủ tiền mua hệ thị giác công nghiệp, nhưng kiểm tra mắt người thì mệt mỏi, bỏ sót lỗi hiếm. Trên r/manufacturing, câu hỏi “AI use case nào thật sự hiệu quả” nhận 41 bình luận; nhiều người nói kiểm tra mắt người vẫn cần cho lỗi hiếm và lô nhỏ ([thread](https://www.reddit.com/r/manufacturing/comments/1l35dhc/)).

**Nghiên cứu đỡ lưng.** Bộ dữ liệu và benchmark lỗi viên thuốc (Pharmaceutics 2026, [PMC13708589](https://europepmc.org/articles/PMC13708589)); phát hiện bọt khí trong ảnh shearography lốp (Sensors 2026, [PMC13766374](https://europepmc.org/articles/PMC13766374)).

**Sản phẩm trên Pi 5.** Một trạm ảnh cố định, một loại lỗi, đèn chiếu cố định, model nhỏ; phát hiện lỗi và đếm; giao diện cho tổ trưởng; nhật ký.

**Chỉ số.** Precision/recall trên tập tách ca; số dương tính giả mỗi 1.000 sản phẩm; thời gian mỗi ảnh; FPS.

**Đã có gì.** Cognex, Keyence và nhiều hệ công nghiệp; nhưng giá cao.

**Còn trống.** Hệ **học ít mẫu** cho lỗi hiếm, chạy biên, giá sinh viên.

**Rủi ro.** Cần xưởng và mẫu lỗi thật; nếu chỉ có ảnh tổng hợp thì kết quả không đáng tin.

**Ba mốc.** M1 một trạm một lỗi; M2 hai trạm + hàng đợi sự kiện; M3 học ít mẫu + hiệu chuẩn theo ca.

---

### A5. Giám sát cabin chống bỏ quên trẻ trên xe đưa đón

**Bám đề tài:** HK2 #40 (ADAS, nhánh in-cabin), #31 HK1 (chất lượng thực phẩm trong tủ — cùng họ “cảm biến + board”).

**Nỗi đau thật.** Trẻ bị bỏ quên trong xe kín có thể tử vong trong thời gian ngắn; giải pháp nút bấm cuối xe bị “bấm đối phó”. Euro NCAP đã có **SD 102 — CPD evaluation v2.1** trong protocol Safe Driving 2026 ([nguồn](https://www.euroncap.com/safe-driving/)), tức bài toán có chuẩn đánh giá.

**Nghiên cứu đỡ lưng.** SVIRO (WACV 2020, [arXiv:2001.03483](https://arxiv.org/abs/2001.03483)), TICaM (2021, [arXiv:2103.11719](https://arxiv.org/abs/2103.11719)), MDSP (IV 2022, [arXiv:2205.01515](https://arxiv.org/abs/2205.01515)), và Moussa 2023 đạt recall 96%/precision 95% trên dataset gom từ online ([PMC10457746](https://europepmc.org/articles/PMC10457746)).

**Sản phẩm trên Pi 5.** Camera góc rộng trên trần + detector người/trẻ/ba lô + nhiệt độ cabin; logic “còn người sau khi tắt máy T phút”; cảnh báo hai tầng.

**Chỉ số.** Recall theo tư thế (ngồi, nằm, bị che một phần) với khoảng tin cậy; số báo nhầm mỗi 100 chuyến; thời gian phát hiện.

**Rủi ro.** Không thử trẻ thật; MLX90640 32×24 không phủ nổi xe 29 chỗ — phải thu hẹp xe 16 chỗ hoặc dùng nhiều cảm biến.

---

### A6. Giám sát chuỗi lạnh và tủ bảo quản thực phẩm

**Bám đề tài:** HK1 #31 (Nguyễn Hoài Nhân — “thiết bị kiểm soát chất lượng thực phẩm trong tủ lạnh”, có Raspberry Pi).

**Nỗi đau thật.** Thực phẩm hỏng do mất lạnh âm thầm; nhà hàng, bếp công nghiệp, xe lạnh đều cần biết tủ có giữ nhiệt hay không. Nghiên cứu Materials 2026 dùng dữ liệu cảm biến IoT để **tự phát hiện tủ cách nhiệt hỏng** ([PMC13706762](https://europepmc.org/articles/PMC13706762)).

**Sản phẩm trên Pi 5.** Cảm biến nhiệt/ẩm trong tủ + camera nhìn cửa/tình trạng hàng + gateway; phát hiện cửa mở lâu, nhiệt vượt ngưỡng, chu kỳ lạnh bất thường; cảnh báo.

**Chỉ số.** Thời gian phát hiện sự cố; số báo nhầm mỗi tuần; độ trễ cảm biến; FPS nếu có camera.

**Đã có gì.** Nhiều cảm biến nhiệt IoT giá rẻ; nhưng ít hệ phát hiện **hỏng tủ** chứ không chỉ “quá nhiệt”.

**Còn trống.** Chẩn đoán suy giảm cách nhiệt theo thời gian, không chỉ vượt ngưỡng.

**Rủi ro.** Cần tủ thật và vài tuần dữ liệu; mùa nóng ảnh hưởng.

---

### A7. Camera phát hiện xe đi sai làn / dừng đỗ sai

**Bám đề tài:** HK2 #37 và #50 (Duy — “camera nhận dạng xe đi sai làn đường”), #41 (LDW).

**Nỗi đau thật.** Ùn tắc và tai nạn do xe lấn làn, dừng đỗ sai; lực lượng chức năng cần bằng chứng.

**Sản phẩm trên Pi 5.** Camera nhìn một đoạn đường; phát hiện xe + vạch; xác định xe nằm ngoài làn trong T giây; chụp bằng chứng.

**Chỉ số.** Precision/recall mức sự kiện; FPR mỗi giờ; ảnh bằng chứng có đủ biển số không.

**Rủi ro cao.** Vạch mờ, xe máy che, camera lệch; kết luận sai gây tranh chấp. Đây là đề tài **khó nhất** trong nhóm giao thông, không nên chọn làm mốc 1.

---

### A8. Điểm danh và phân tích lớp học

**Bám đề tài:** HK2 #34, #23 (chấm công bằng khuôn mặt), HK1 #32 (nhận diện khuôn mặt kiểm tra ID).

**Nỗi đau thật.** Điểm danh thủ công tốn thời gian; nhưng đây là thị trường đã bão hòa, và nhận diện khuôn mặt trong trường học là dữ liệu sinh trắc học rất nhạy cảm.

**Kết luận.** Chỉ nên chọn nếu có yêu cầu cụ thể từ trường và có phương án đồng thuận, xóa dữ liệu. Không phải đề tài có đóng góp kỹ thuật mạnh.

---

### A9. Phát hiện gian lận quy trình order tại quán cafe

**Bám đề tài:** HK2 #46 (Cương).

**Nỗi đau thật.** Thất thoát do nhân viên không tạo bill, đổi bill, thu tiền không xuất bill. Đây là bài toán “shrinkage” có thật trong bán lẻ.

**Sản phẩm trên Pi 5.** Camera nhìn quầy + đối chiếu sự kiện POS (nếu có API) hoặc nhận diện hành vi đưa tiền/đưa đồ; cảnh báo ca bất thường.

**Rủi ro.** Rất khó đo “gian lận” nếu không có nhãn thật; dễ thành hệ giám sát nhân viên. Chỉ nên làm nếu có quán hợp tác và nhãn do quản lý xác nhận.

---

### A10. Gateway AIoT cho đội xe: chỉ gửi sự kiện, không gửi video

**Bám đề tài:** HK2 #38 (AI trong IoT), #20 (Gateway Raspberry Pi), #40 (ADAS).

**Nỗi đau thật.** Xe chạy qua hầm/đèo mất 4G; gửi video thô tốn cước; chủ xe cần bằng chứng sự kiện chứ không cần xem camera liên tục.

**Sản phẩm trên Pi 5.** Thiết bị biên phát sự kiện có cấu trúc (loại, thời điểm, độ tin cậy, vector, hash); lưu đệm khi mất mạng; đồng bộ bù khi có mạng; bảng sự kiện cho đội xe.

**Chỉ số.** Băng thông tiết kiệm so với gửi clip; 0% mất sự kiện khi mất mạng 30 phút; độ trễ từ sự kiện đến bảng.

**Đã có gì.** Samsara/Lytx có telematics; nhưng kiến trúc “chỉ sự kiện + hash” cho đội xe nhỏ Việt Nam là chỗ còn trống.

**Đây là mốc 3 tốt nhất** cho bất kỳ đề tài nào ở trên, vì nó là lớp hệ thống, không phụ thuộc model.

## 4. Bảng xếp hạng

Điểm 1–5. “Khả thi” là khả năng hoàn thành trong một học kỳ với Pi 5 4GB.

| Mã | Đề tài | Nỗi đau | Khả thi | Dữ liệu | Pháp lý | Liên thông 3 mốc | Tổng |
|---|---|---|---|---|---|---|---|
| A1 | DMS xe khách/xe tải | 5 | 5 | 4 | 3 | 5 | **22** |
| A2 | Trạm cân chống gian lận | 5 | 4 | 4 | 4 | 5 | **22** |
| A3 | An toàn công trường (cẩu/PPE) | 5 | 4 | 3 | 4 | 4 | **20** |
| A4 | Kiểm tra chất lượng nhà máy nhỏ | 4 | 4 | 3 | 5 | 4 | **20** |
| A5 | Chống bỏ quên trẻ trên xe | 5 | 3 | 3 | 3 | 3 | **17** |
| A6 | Chuỗi lạnh / tủ thực phẩm | 3 | 4 | 4 | 5 | 3 | **19** |
| A7 | Xe sai làn | 4 | 2 | 3 | 3 | 3 | **15** |
| A8 | Điểm danh lớp học | 3 | 5 | 3 | 2 | 2 | **15** |
| A9 | Gian lận quán cafe | 4 | 2 | 1 | 2 | 2 | **11** |
| A10 | Gateway sự kiện đội xe | 4 | 5 | 4 | 5 | 5 | **23** (nhưng nên là mốc 3, không phải mốc 1) |

## 5. Nên chọn thế nào

**Nếu muốn chắc chắn xong và khớp GVHD:** A1 (DMS) làm xương sống, A10 làm mốc 3.

**Nếu muốn sản phẩm có khách hàng cụ thể, ít cạnh tranh học thuật:** A2 (trạm cân) — đúng đề tài #43 của thầy Cương, có nghiên cứu cân động đỡ lưng, và bài toán gian lận quy trình rất Việt Nam.

**Nếu muốn an toàn lao động:** A3 (cẩu tháp/PPE) — đúng đề tài #47 của thầy Cương, có nhiều bài PPE nhẹ để so sánh.

**Nếu muốn công nghiệp:** A4 — nhưng phải có xưởng.

**Không nên chọn làm mốc 1:** A7 (sai làn) vì quá khó; A9 (cafe) vì không có nhãn; A5 (trẻ em) vì rủi ro đạo đức và cảm biến.

## 6. Đề tài trong danh sách không nên chọn cho Pi 5

| Nhóm | Vì sao |
|---|---|
| RISC-V, FPGA, CGRA, mật mã hậu lượng tử | Cần EDA/FPGA, không phải edge AI; Pi 5 không thay được |
| Mô phỏng lượng tử, COMSOL, vật liệu | Cần phần mềm chuyên dụng và phòng thí nghiệm |
| EEG/ECG/gluco không xâm lấn | Cần phần cứng analog, hội đồng y sinh; không phải edge AI |
| Smart mirror, DMX nhạc nước | Không có nỗi đau trả tiền; dễ thành demo |
| Blockchain IoT, IoT Agent | Nghiêng về phần mềm; không cần Pi 5 |

## 7. Ba mốc cho hai lựa chọn mạnh nhất

### Nếu chọn A1 — DMS

- **Mốc 1:** mắt nhắm, ngáp, tư thế đầu trên Pi 5 CPU; hiệu chuẩn theo người; FPR/giờ ở recall 90%.
- **Mốc 2:** thêm Hailo-8L + một ngữ cảnh đường (xe phía trước/tạt đầu); cảnh báo tiếng Việt; đo ΔFPR.
- **Mốc 3:** kiến trúc sự kiện + store-and-forward + đo ngoài hiện trường; so sánh PTQ/QAT ở PyTorch (không hứa QAT trên Hailo).

### Nếu chọn A2 — Trạm cân

- **Mốc 1:** đọc cân + ALPR trên Pi; đối chiếu biển số và trọng lượng.
- **Mốc 2:** kiểm tra chéo quy trình (vào không cân, cân hai lần, che biển) + cảnh báo.
- **Mốc 3:** thử tại trạm/bãi giả lập, đo tỷ lệ phát hiện gian lận và báo nhầm; nhật ký chống sửa.

## 8. Việc phải làm trước khi đăng ký

1. Hỏi GVHD hai câu: (a) có chấp nhận đề tài ngoài danh sách nhưng đúng hướng không (ghi chú cuối PDF cho phép); (b) với A1, DFC Hailo có hỗ trợ QAT không.
2. Với A2: xin một buổi quan sát trạm cân, hoặc mượn cân điện tử + camera để dựng bãi giả lập.
3. Với A3/A4: tìm một công trường/xưởng cho phép chụp ảnh.
4. Đo trước khi mua: chạy thử detector trên Pi 5 xem FPS thực, rồi mới quyết Hailo-8L hay 8.

## Nguồn đã đọc

- Hai PDF danh sách đề tài (đã trích toàn văn ở trên).
- Hagmanns và cộng sự, Sensors 2024, cân động + camera bánh xe: [PMC11678939](https://europepmc.org/articles/PMC11678939).
- Park và cộng sự, Sensors 2026, depth map phát hiện đổi tải thùng: [PMC13611111](https://europepmc.org/articles/PMC13611111).
- Yu và cộng sự, Sci Rep 2026, PPE nhà máy thủy điện: [PMC13276164](https://europepmc.org/articles/PMC13276164).
- Liu và cộng sự, Sci Rep 2025, an toàn làm việc trên cao: [PMC12508432](https://europepmc.org/articles/PMC12508432).
- Zuo và cộng sự, Sensors 2025, mũ bảo hộ nhẹ: [PMC12736895](https://europepmc.org/articles/PMC12736895).
- Lorenc và cộng sự, Materials 2026, chẩn đoán tủ lạnh từ dữ liệu IoT: [PMC13706762](https://europepmc.org/articles/PMC13706762).
- Moussa và cộng sự, Sensors 2023, CPD: [PMC10457746](https://europepmc.org/articles/PMC10457746).
- SVIRO: [arXiv:2001.03483](https://arxiv.org/abs/2001.03483); TICaM: [arXiv:2103.11719](https://arxiv.org/abs/2103.11719); MDSP: [arXiv:2205.01515](https://arxiv.org/abs/2205.01515).
- Euro NCAP, SD 102 CPD evaluation v2.1: [Safe Driving protocols](https://www.euroncap.com/safe-driving/).
- r/Truckers, camera AI trong cabin: [bài 1](https://www.reddit.com/r/Truckers/comments/1nx5khk/my_company_has_ai_inward_facing_cameras/), [bài 2](https://www.reddit.com/r/Truckers/comments/1c26qfr/how_many_of_you_have_ai_enabled_driver_facing/).
- r/manufacturing, AI trong sản xuất: [thread](https://www.reddit.com/r/manufacturing/comments/1l35dhc/).

## Giới hạn

- API tìm kiếm web trả HTTP 402 trong phiên này; không rà được báo chí Việt Nam bằng truy vấn tự do. Các con số về tai nạn, xe quá tải, thất thoát chuỗi lạnh **chưa được kiểm chứng** và không được đưa vào báo cáo nếu chưa có nguồn.
- Các bài báo chỉ đọc tóm tắt Europe PMC/arXiv, chưa đọc toàn văn và bảng phụ.
- Chưa đo FPS thật trên Pi 5; mọi nhận định hiệu năng là suy luận từ cấu hình.
