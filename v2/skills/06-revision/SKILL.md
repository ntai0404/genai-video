---
name: revision
description: Bảo vệ duyệt
---
# Bảo vệ duyệt · V0.2.1

- Đầu vào — nguồn đã ghim.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Băm theo D6 trước và sau dựng, khi duyệt và giao. Lưu lịch sử. Đổi cue chỉ cập nhật các lớp liên quan. Trừ ngân sách.
- Đầu ra — revision và lịch sử sửa.
- Kiểm — Thay nhạc độc lập giữ hash hình, duyệt lại master.
- Dừng khi hết lượt hoặc nguồn đổi giữa chừng.
- Thay thế — giữ bản cũ riêng và dựng lại phần ảnh hưởng.
- Đổi nguồn, phép đổi, quyền, brief, shot, cue, mã hoặc tài liệu duyệt thì kiểm lại phần phụ thuộc. Tạo revision riêng. Bảo toàn bản bị từ chối và ghi lý do. Gói schema 1 chỉ dùng làm chứng cứ lịch sử, không kế thừa PASS.
- Đổi hình xuất từ editor cần duyệt lại. Nếu chỉ đổi tiếng, kiểm cả hai kênh khi có. Không tái sử dụng duyệt cũ khi công cụ đã đổi.
