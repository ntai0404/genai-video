---
name: deliver
description: Bàn giao tái dựng
---
# Bàn giao tái dựng · V0.2.1

- Đầu vào — hai duyệt và quyền.
- Điều kiện — đọc được đầu vào và có quyền dùng trong phạm vi job.
- Thao tác — Lập manifest D8. Mở thử từ vùng sạch, so hash mọi tệp và đủ biến thể. Chuyển gói sang đích mới.
- Đầu ra — manifest và nguồn được phép.
- Kiểm — Đối chiếu lại quyền, ghi công, cách phục hồi và giới hạn.
- Dừng khi digest lệch hoặc đích tồn tại.
- Thay thế — xuất gói nội bộ riêng nếu đủ quyền và đúng brief.
- Chạy gate rồi deliver trên nguồn hiện tại. Bằng chứng thiếu, hết hạn, thay đổi, chưa kiểm, FAIL hoặc BLOCKED đều chặn. So lại nguồn, phạm vi, ghi công và quyền kèm tệp. Chỉ khi đủ mọi biến thể mới bàn giao nội bộ. verify chỉ kiểm kê. Không dùng công cụ trong gói cũ để mở khóa bản mới.
