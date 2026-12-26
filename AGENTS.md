# AGENTS.md — Quy tắc Dự án Đồ án 1 (`D:\DA_1`)

Tệp này định nghĩa các quy tắc cố định cho mọi phiên làm việc của Antigravity trong workspace `D:\DA_1`.

## 1. Nguồn sự thật & Phạm vi khóa của Đồ án 1

- Nguồn phạm vi cao nhất: `Docs/Mẫu đăng ký (Đề cương chi tiết).pdf` (đã ký bởi ThS. Phan Đình Duy, Trịnh Đông Nhiên – 24521271, Ông Trí Nguyên – 24521201).
- **Phạm vi Đồ án 1:** Chỉ tập trung xây dựng hệ thống **DMS lõi chạy 100% offline trên CPU Raspberry Pi 5 (4GB RAM)** với **Camera NoIR + đèn IR 850nm**.
- **Không tự ý mở rộng phạm vi (Scope Creep):** Không thêm code camera thứ 2 ADAS, không đòi hỏi phần cứng AI HAT+/Hailo hay QAT INT8 trong mã nguồn chạy Đồ án 1 (chỉ giữ kiến trúc/schema mở rộng sạch như `"adas_context": null` cho Đồ án 2).
- **Ranh giới an toàn:** Chỉ cảnh báo cục bộ (âm thanh/hình ảnh) và ghi log; tuyệt đối không thiết kế điều khiển vô-lăng/phanh/CAN.

## 2. Quy ước Kỹ thuật Bắt buộc

- **Chuẩn hóa thuật ngữ:**
  - Nhắm mắt kéo dài = `EAR` / `PERCLOS`.
  - Ngáp = `MAR` (*Mouth Aspect Ratio*) — không đặt tên biến là `YAW` cho độ mở miệng để tránh nhầm với góc quay đầu `Yaw` trong Head Pose (`Pitch / Yaw / Roll`).
- **Đo thời gian sự kiện:** Bắt buộc dùng `time.monotonic()` (giây thực tế), **không bao giờ** đếm thời lượng sự kiện chỉ bằng số frame.
- **Không hard-code ngưỡng:** Mọi ngưỡng DMS, tham số calibration, camera và đường dẫn model phải nạp từ file YAML trong `configs/`.
- **Chống rò rỉ dữ liệu:** Luôn chia tập `subject-disjoint` / `session-disjoint`; tuyệt đối không dùng tập `test` để tinh chỉnh ngưỡng.
- **Chống vi phạm quyền riêng tư:** Tuyệt đối không commit video/ảnh khuôn mặt (`data/raw/`, `data/processed/`) lên Git và không ghi video mặt thô mặc định trong chế độ vận hành.

## 3. Vòng lặp Xây dựng & Kiểm thử Khóa Bước Bắt buộc (Step-Gated Build-Verify-Fix)

- **Bắt buộc tuân thủ skill `dms-verified-build-loop`** trong mọi phiên viết code, sửa lỗi, tích hợp hoặc chạy thực nghiệm cho `DA_1`:
  1. Trước khi làm mỗi bước $k$, chốt tiêu chí nghiệm thu & lệnh kiểm thử của bước đó.
  2. Sau khi làm xong bước $k$, **bắt buộc chạy cổng kiểm thử tự động** bằng `.agents/skills/dms-verified-build-loop/scripts/run_step_gate.py` (Gate A: cú pháp/YAML/guardrails + Gate B: `pytest` + Gate C: chạy thực thi thật kèm bằng chứng).
  3. **Chưa PASS không được đi tiếp:** Nếu bất kỳ cổng nào `FAIL`, phải sửa tận gốc và chạy lại cho đến khi `OVERALL: PASS` (`exit 0`) mới được phép chuyển sang bước $k+1$. Cấm xóa hoặc làm yếu test để qua cổng.

## 4. Sử dụng Skills cục bộ & Quản trị Phiên làm việc

- Toàn bộ 11 skills chuyên môn của dự án nằm trong `.agents/skills/` (xem bảng mô tả tại `.dsh/README.md`). Khi làm việc ở bước nào (xây dựng khóa bước, bring-up NoIR/IR, code DMS, gán nhãn dữ liệu, pytest/sync, benchmark, viết báo cáo/demo), hãy đọc và tuân thủ đúng skill tương ứng trong `.agents/skills/`.
- **Đầu phiên làm việc:** Đọc `HANDOFF.md` để nắm trạng thái mới nhất và việc cần làm tiếp theo.
- **Cuối phiên làm việc có thay đổi code/kế hoạch:** Cập nhật `HANDOFF.md` và đánh dấu tiến độ trong `ROADMAP.md`.
