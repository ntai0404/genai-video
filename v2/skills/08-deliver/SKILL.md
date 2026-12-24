---
name: deliver
description: Bàn giao tái dựng
---
# Bàn giao tái dựng · V0.2.1

- Đầu vào — hai duyệt, nguồn và phạm vi bàn giao.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Lập manifest D8. Mở thử từ vùng sạch, so hash mọi tệp và đủ biến thể. Chuyển gói sang đích mới.
- Đầu ra — manifest cùng các đầu vào của gói nội bộ.
- Kiểm — Đối chiếu lại quyền, ghi công, cách phục hồi và giới hạn.
- Dừng khi digest lệch hoặc đích tồn tại.
- Thay thế — giữ bản làm việc nội bộ khi chưa có quyết định công bố.
- Chạy gate rồi deliver trên nguồn hiện tại. Bằng chứng bắt buộc về nguồn và QA thiếu, thay đổi, chưa kiểm, FAIL hoặc BLOCKED đều chặn. Giấy phép chưa rõ chỉ ghi nhận cho việc công bố sau này. Gói internal ghi publication NOT_ASSESSED. Không tự đăng, push media hoặc gửi ra ngoài. Chỉ khi đủ mọi biến thể mới bàn giao nội bộ. verify chỉ kiểm kê. Không dùng công cụ trong gói cũ để mở khóa bản mới.
- Giao cả SRT rời, nguồn hình từ editor và thông tin phụ thuộc khi dùng. Nêu rõ phạm vi đã kiểm, thành phần tùy chọn, phần thử nghiệm chưa nghiệm thu và nơi lưu gói nội bộ.
- Với job học từ mẫu, so mã nghiên cứu và băm blueprint đã gắn với brief. Chạy lại Gate trên bản đóng gói, kể cả khi chỉ đổi một lớp tiếng. Nếu có cảnh báo trùng mẫu, kiểm nguồn, thay tài sản và duyệt lại. Không xóa liên kết cách ly. Báo cáo có ảnh mẫu chỉ mở tại máy.
