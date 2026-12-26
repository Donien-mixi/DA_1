# Quản lý Trọng số Mô hình (`models/`)

Không commit trực tiếp các file trọng số lớn (`.task`, `.onnx`, `.tflite`, `.pth`, `.hef`) vào Git (đã được chặn trong `.gitignore`).

Mỗi mô hình sử dụng trong Đồ án 1 phải ghi rõ nguồn tải, phiên bản và mã băm `SHA256` tại bảng dưới đây để đảm bảo 2 thành viên và Raspberry Pi 5 chạy đúng cùng một bản mô hình:

| Tên file cục bộ | Backend | Input Shape | Nguồn tải chính thức | SHA256 | Trạng thái |
|---|---|---|---|---|---|
| `face_landmarker.task` | MediaPipe Tasks CPU (float16, 3.76 MB) | RGB frame (`478` landmarks) | `https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task` | `64184E229B263107BC2B804C6625DB1341FF2BB731874B0BCC2FE6544E0BC9FF` | **Đã tải & xác minh (Baseline chính)** |
| `pipnet_98.onnx` | ONNX Runtime CPU | `[1, 3, 256, 256]` | PIPNet-98 (xuất ONNX FP32) | *(điền sau khi export)* | Tùy chọn đối chứng |
