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
- Chọn theo [bảng phương pháp](../../README.md#method). Dùng Pillow cho khung đơn giản, GiveMotion cho HTML cần lặp nhanh, [HyperFrames](../../HyperFrames.md) khi cần kiểm layout, motion, zoom chữ, video lồng hoặc WebGL. Không bắt buộc cài engine không dùng.
- Với HyperFrames 0.10.63, chốt mốc WAV 48 kHz trước. Trong job mới dưới runs/, khai plan.json và hf/index.html cùng biên. Chép vendor đã khóa, giữ thông báo giấy phép, tuyệt đối không CDN. Dùng tên three.min.js. Chạy hyperframes.py lint, check, motion nếu có index.motion.json, snapshot --at 1 --zoom '#title' rồi render. Mặc định SW một worker cho 2D. Dùng --browser-gpu nhất quán cho kiểm và dựng WebGL. Tránh backdrop-filter blur trên video, xem biên chữ và đối chiếu từng đoạn với nguồn. Kiểm log và ảnh, kể cả cảnh báo không chặn.
- Dùng hyperframes.bind(plan) để ghim picture.mp4, picture.receipt.json và sample theo shot. Khai riêng quyền nguồn còn thiếu. Giữ voice.json, SRT và cue miệng theo [skill audio](../05-audio/SKILL.md). Không nướng tiếng vào picture. Duyệt cả master đã ghép và đối chiếu từng engine:sN. Dựng lại bằng revision mới khi nguồn hoặc timing đổi.
- Dùng scene.py hoặc nhập picture theo v2/README.md. Khai nguồn hình thực trong visual và shotAssets. Giữ log công cụ ngoài, mẫu có hash và liên kết shot. Nội suy tư thế là thử nghiệm tùy chọn, kiểm riêng từng chỗ che khuất và chuyển động nhanh.
