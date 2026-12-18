---
name: shot
description: Dựng theo biên
---
# Dựng theo biên · V0.2.1

- Đầu vào — storyboard đã duyệt.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Tính timeline bằng tick ở biên tuyệt đối. Ghi nguồn, lệnh, phiên bản và seed. Kiểm màu, alpha, khung đầu cuối và nối cảnh.
- Đầu ra — timeline.json, shot.json và media.
- Kiểm — Đối chiếu số frame, cue và khả năng ghép.
- Dừng khi thiếu asset hoặc khoảng trống ngoài dự tính.
- Thay thế — xuất frame rời từ editor khác.
- Giữ bản gốc đã ghim làm chuẩn độc lập. Bản dẫn xuất phải khai parent, parentHash, operation đúng giới hạn chỉnh sửa của brief. Đường Python so vùng [x,y,w,h] trong frames [đầu,cuối), ảnh fit nguyên tỉ lệ hoặc đoạn video excerpt cùng FPS từ offset frame. Không che, lật hoặc vẽ lại chi tiết bắt buộc. Thiếu phép đo phù hợp thì BLOCKED.
- Dùng scene.py hoặc nhập picture theo v2/README.md. Khai nguồn hình thực trong visual và shotAssets. Giữ log công cụ ngoài, mẫu có hash và liên kết shot. Nội suy tư thế là thử nghiệm tùy chọn, kiểm riêng từng chỗ che khuất và chuyển động nhanh.
