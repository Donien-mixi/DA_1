---
name: de-tai-3-moc-edge-adas-dms
description: >-
  Thiết kế, đối chiếu và khóa phạm vi lộ trình 3 mốc liên thông (Đồ án 1 → Đồ án 2 → Khóa luận tốt nghiệp)
  theo hướng Edge AI, AIoT, DMS và ADAS trên Raspberry Pi 5 / AI HAT+ / Jetson, gắn với định hướng của
  ThS. Phan Đình Duy (Khoa KTMT - UIT). Dùng khi chọn đề tài, chia phạm vi từng học kỳ, viết câu đăng ký
  hoặc kiểm tra tính khả thi trước khi code.
---

# Lộ trình 3 mốc Edge AI / AIoT / DMS / ADAS (KTMT - UIT)

## 1. Nguyên tắc thiết kế 3 mốc

- **Mỗi mốc tự đứng được**: Nếu dừng ở Đồ án 1 hoặc Đồ án 2, sản phẩm và số đo của mốc đó vẫn đủ bảo vệ độc lập.
- **Tăng dần chiều sâu, không dàn trải**:
  - **Đồ án 1 (Perception + Edge Baseline)**: Một bài toán thị giác biên rõ ràng, một luồng camera, có baseline FP32 vs INT8 và số đo thật trên phần cứng mục tiêu.
  - **Đồ án 2 (Temporal Logic / Multi-task / Hardware Acceleration)**: Nâng từ phát hiện khung hình đơn sang **logic sự kiện theo thời gian** (giảm báo nhầm FPR/giờ) hoặc **đa nhiệm / QAT** (nhiều tác vụ ADAS hoặc kết hợp DMS + cảnh báo làn/biển báo trên cùng phần cứng).
  - **Khóa luận tốt nghiệp (Đóng góp nghiên cứu + Hệ thống AIoT)**: Có câu hỏi nghiên cứu đo được (ví dụ: QAT vs PTQ trên tác vụ ADAS/DMS, kiến trúc đa luồng bảo vệ riêng tư chỉ gửi sự kiện/đặc trưng qua MQTT/4G, đánh giá ngoài hiện trường hoặc phân tích đánh đổi chính xác – trễ – công suất).
- **Khớp hướng ThS. Phan Đình Duy (KTMT - UIT)**:
  - Danh sách đề tài HK1 & HK2 2025–2026 gồm: YOLO/SSD/Mask-RCNN trên Raspberry/Jetson, Edge Computing, AI trong IoT, nhận diện biển báo giao thông, xe đi sai làn, ADAS, LDW/LKA, ACC.
  - Hướng công bố gần đây của thầy: QAT cho mô hình học sâu ADAS (RIVF 2025), Multi-task Segmentation (`TwinMixing`, 2026), nhận diện gọn nhẹ trên thiết bị biên.
  - Ghi chú cuối PDF của khoa: sinh viên có thể trao đổi trực tiếp với GV để đăng ký đề tài mới/mở rộng đúng chuyên môn.

## 2. Ranh giới an toàn & pháp lý bắt buộc

- **Không nhận điều khiển xe thật**: Không can thiệp phanh, vô-lăng, chân ga hoặc bus CAN điều khiển; chỉ làm **cảnh báo cục bộ và ghi nhật ký sự kiện**.
- **Không hứa chứng nhận ô tô**: Không tuyên bố đạt ISO 26262, ASIL hay Euro NCAP chính thức; chỉ lấy tiêu chí đó làm động lực thiết kế và chuẩn đánh giá mô phỏng/thử nghiệm.
- **Riêng tư dữ liệu cabin**: Không lưu/đẩy video mặt tài xế thô lên cloud mặc định; dữ liệu tự thu phải có đồng thuận và tách theo người (subject-disjoint) giữa train và test.
- **Thử nghiệm OMS/trẻ em (nếu có)**: Tuyệt đối không thử nghiệm trên trẻ em thật trong xe kín; dùng mô hình/búp bê hoặc tình nguyện viên người lớn đồng thuận.

## 3. Bộ câu hỏi khóa phạm vi cho từng mốc

Trước khi viết code cho một mốc, phải trả lời bằng văn bản:

1. **Tên đăng ký đề tài** (khớp danh mục PDF của thầy hoặc bản đã thống nhất với GVHD).
2. **Phần cứng chạy thật**: Raspberry Pi 5 4GB thuần CPU, Pi 5 + AI HAT+ (Hailo-8L 13 TOPS hay Hailo-8 26 TOPS), hay Jetson Nano/Orin Nano.
3. **Nguồn dữ liệu**: Tập công khai nào (DMD, YawDD, BDD100K, CULane, Zalo AI Traffic Sign...) + tập tự quay (bao nhiêu người/buổi, có đồng thuận chưa).
4. **Chỉ số nghiệm thu chính**: Ví dụ mAP@50, mIoU, FPR/giờ ở recall cố định, độ trễ end-to-end (ms), FPS pipeline, công suất (W).
5. **Việc cố ý KHÔNG làm trong học kỳ này**.

## 4. Liên kết kỹ năng tiếp theo

- Tối ưu & lượng tử hóa mô hình (PTQ / QAT / HEF): `edge-quantization-qat-ptq`
- Đánh giá dữ liệu & giảm báo nhầm DMS/ADAS: `dms-adas-event-validation`
- Đo hiệu năng phần cứng chuẩn hóa: `edge-benchmark-protocol`
- Cài đặt & kiểm tra Pi 5 + AI HAT+: `rpi5-hailo-bringup`
