# Đề xuất Đề tài (Hướng 1): Hệ thống Giám sát Tài xế Hiểu Ngữ cảnh kết hợp ADAS & Lượng tử hóa tại Biên

- **Sinh viên thực hiện:** *(Điền họ tên & MSSV)*
- **Giảng viên hướng dẫn dự kiến:** ThS. Phan Đình Duy (`duypd@uit.edu.vn`) — Khoa Kỹ thuật Máy tính, UIT
- **Định hướng:** Lộ trình 3 mốc liên thông (**Đồ án 1 → Đồ án 2 → Khóa luận tốt nghiệp**)
- **Phần cứng hiện có:** Raspberry Pi 5 (4GB RAM) *(đã sẵn sàng môi trường SSH)*

---

## 1. Bối cảnh & Bài toán thực tế tại Việt Nam

Từ **01/01/2025**, **Luật Trật tự, an toàn giao thông đường bộ 2024** (cùng các Nghị định 151, 158, 168/2024/NĐ-CP và QCVN 06:2024/BCA) bắt buộc xe kinh doanh vận tải lắp thiết bị giám sát hình ảnh người lái. Tuy nhiên, khi triển khai trên đường phố Việt Nam, các hệ thống DMS truyền thống dùng ngưỡng tĩnh (*ví dụ: quay đầu > 2–3 giây = báo động*) thường gặp **tỷ lệ báo nhầm (False Positive) rất cao**:
- Mật độ **xe máy luồn lách, tạt đầu** dày đặc buộc tài xế phải liếc gương chiếu hậu 2–3 giây thường xuyên.
- Điều kiện tài xế Việt Nam (đeo kính cận/kính râm, ánh sáng chói/đêm) khiến thuật toán tĩnh dễ kêu liên tục gây khó chịu.
- Ở vùng đèo/hầm mất sóng 4G, việc truyền dữ liệu liên tục dễ gián đoạn và tốn băng thông.

**Ý tưởng cốt lõi:** Thay vì đánh giá khuôn mặt tài xế tách rời, hệ thống sẽ kết hợp **luồng giám sát tài xế (DMS)** với **luồng ngữ cảnh đường phía trước (ADAS)** để ra quyết định theo ngữ cảnh (*Context-Aware Risk Fusion*):
- *Đường thoáng, đúng làn:* tài xế liếc gương 2–3 giây → **không báo nhầm**.
- *Có xe máy tạt đầu / xe trước phanh gấp / xe đang lệch làn:* chỉ cần tài xế mất tập trung ngắn (1.0–1.5 giây) → **cảnh báo ngay**.
- Áp dụng **QAT (Quantization-Aware Training)** (kế thừa hướng nghiên cứu RIVF 2025 & *TwinMixing* 2026 của thầy) để nén mô hình xuống **INT8** chạy mượt tại biên mà không sụt độ chính xác ở các đối tượng nhỏ/khó (xe máy ban đêm, vạch làn mờ, biển báo Việt Nam).

---

## 2. Lộ trình dự kiến theo 3 mốc (để thầy góp ý điều chỉnh)

| Mốc | Trọng tâm dự kiến | Gắn với danh mục đề tài của thầy | Đầu ra & Chỉ số kỳ vọng |
|---|---|---|---|
| **Đồ án 1** | **DMS lõi thích ứng người Việt trên RPi 5 (CPU):** Phát hiện nhắm mắt (EAR/PERCLOS), ngáp (MAR), hướng đầu (Head Pose) có hiệu chuẩn từng người (5–10s đầu) và làm mượt theo thời gian thực (`monotonic clock`). | `#33` (Edge Computing) hoặc tên mở rộng | Giảm báo nhầm (`FPR/giờ ≤ 1.0` tại `Event Recall ≥ 90%`) trên tập tự thu người Việt; đo FPS pipeline, latency p50/p95, nhiệt độ. |
| **Đồ án 2** | **Context-Aware DMS + ADAS Fusion:** Thêm camera thứ 2 nhận diện làn đường (LDW), xe/xe máy tạt đầu phía trước (và tùy chọn biển báo VN), kết hợp bộ hợp nhất rủi ro theo ngữ cảnh trên phần cứng tăng tốc NPU/GPU biên. | `#40` (ADAS), `#41` (LDW) hoặc `#26` (Biển báo) | Chứng minh giảm rõ rệt `FPR/giờ` (mục tiêu ≥ 35–45%) so với DMS đơn lẻ; đạt tốc độ thời gian thực (≥ 20–25 FPS). |
| **KLTN** | **Nghiên cứu QAT & AIoT tại biên:** So sánh đối chứng **FP32 vs PTQ vs QAT (INT8)** trên dữ liệu giao thông Việt Nam; bổ sung lớp **Store-and-Forward** lưu sự kiện cục bộ (chống sửa xóa) và đồng bộ qua MQTT khi có sóng 4G. | Kế thừa **RIVF 2025** (QAT for ADAS) & **TwinMixing 2026** | Chênh lệch độ chính xác QAT vs FP32 nhỏ (`ΔmAP/ΔmIoU ≤ 1.5%`), vượt trội PTQ trên lớp xe máy/vạch mờ; bảng benchmark `FPS/Watt`. |

*(Ranh giới an toàn & đạo đức: Chỉ cảnh báo cục bộ, không can thiệp điều khiển vô-lăng/phanh xe thật; dữ liệu mặt tài xế tự thu có văn bản đồng thuận và không đẩy video thô lên cloud).*

---

## 3. Phương án Dữ liệu & Phần cứng dự kiến

- **Dữ liệu:**
  - *Pre-train:* Tập công khai (`DMD`/`YawDD` cho DMS; `Zalo AI Traffic Sign`, `UIT Traffic Signs`, `BDD100K`/`CULane` cho ADAS).
  - *Fine-tune & Kiểm thử chính:* Tự thu dữ liệu tài xế Việt Nam (có đồng thuận, đa dạng kính cận/kính râm/thiếu sáng IR) và video hành trình đường phố TP.HCM/Thủ Đức; chia tập **subject-disjoint / route-disjoint** để tránh rò rỉ dữ liệu.
- **Phần cứng:**
  - *Đồ án 1:* Raspberry Pi 5 (4GB) đã có + Nguồn 5V/5A + Quạt tản nhiệt + Camera NoIR/IR 850nm.
  - *Đồ án 2–3:* Dự kiến nâng cấp **AI HAT+ Hailo-8 (26 TOPS)** hoặc **Jetson Orin Nano 8GB**.

---

## 4. Các điểm mở mong thầy góp ý & định hướng

1. **Về tính khả thi của phạm vi 3 mốc:** Với Đồ án 1 chỉ chạy thuần CPU trên Raspberry Pi 5 (4GB), phạm vi DMS lõi (chưa ghép ADAS) có vừa sức và đủ chiều sâu để bảo vệ độc lập không ạ?
2. **Về lựa chọn phần cứng cho Mốc 2–3:** Giữa **AI HAT+ Hailo-8 (26 TOPS)** gắn trực tiếp lên Pi 5 và **Jetson Orin Nano 8GB**, thầy khuyên nên theo hướng nào để thuận lợi nhất cho việc triển khai **QAT** và có thể tận dụng thiết bị sẵn có của lab/bộ môn (nếu có)?
3. **Về tên đăng ký Đồ án 1:** Em nên đăng ký theo mã `#33` trong danh mục PDF của thầy hay xin đăng ký tên riêng theo hướng trên ạ?
4. **Về dữ liệu kiểm chứng:** Mức độ dữ liệu tự thu tối thiểu (số người lái/số giờ video) thầy kỳ vọng ở Mốc 1 và Mốc 2 là bao nhiêu để kết quả đánh giá đủ tin cậy khoa học?
