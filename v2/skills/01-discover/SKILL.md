---
name: discover
description: Chọn đường khả thi
---
# Chọn đường khả thi · V0.2.1

- Đầu vào — prompt, chi phí, quyền, tài nguyên.
- Điều kiện — đọc được đầu vào và có quyền dùng trong phạm vi job.
- Thao tác — Chặn chuyển dữ liệu hoặc phí ngoài trước probe. Thử mẫu đúng loại. Ghi phiên bản, thời gian, tài nguyên, lượt gọi và quota UNKNOWN nếu ẩn. So chất lượng, tốc độ và quyền sửa, ưu tiên native đủ điều kiện.
- Đầu ra — capability-log.json.
- Kiểm — Mở mẫu thật, kiểm lại khi đổi môi trường. R7 mặc định NOT_TESTED, ảnh hay sync biên độ không chứng minh bốn hướng mở rộng.
- Dừng khi hết quota mà thiếu đường hợp lệ hoặc cần R7.
- Thay thế — media đã cấp phép hoặc xử lý local.
- Trước chọn công cụ, tách đối tượng có thật, bản do người dùng chỉ định, dữ kiện phải dẫn nguồn và phần sáng tạo. Tìm bằng công cụ phù hợp, ưu tiên nguồn chính chủ và so bản in, ngôn ngữ, thời điểm. Chỉ tải từ nguồn hợp lệ. Kiểm nội dung và quyền riêng. Nếu truy xuất hỏng, thử nguồn khác cho cùng đối tượng hoặc ghi BLOCKED. Không tạo vật thay thế.
