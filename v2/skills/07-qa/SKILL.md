---
name: qa
description: Tách hai quyết định
---
# Tách hai quyết định · V0.2.1

- Đầu vào — master có hash.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Giải mã đầy đủ, so stream, frame, tiếng, chữ với profile. Xem từng shot và nghe bản cuối. Ghi mốc và nhận xét có thể kiểm chứng.
- Đầu ra — technical.json và observations.json, artistic.md và trạng thái approval.json.
- Kiểm — Cả hai đúng revision và hash, VERIFIED PASS. N/A cần lý do.
- Dừng khi thiếu kiểm bắt buộc ghi NOT_TESTED BLOCKED.
- Thay thế — dùng người duyệt hoặc máy đo khác.
- Chép review-form.json thành observations.json. Đối chiếu brief, từng shot, từng required đúng hash và mốc, phụ đề và trọn tiếng master nếu có. Với text so cả điều kiện trong lời và chữ. Với ảnh so nhận diện và ký hiệu. Với bản thu, clip so người nói, sự kiện và đoạn. Mỗi check ghi verdict PASS, FAIL hoặc BLOCKED, evidenceLevel và finding. Không suy verdict từ câu chữ. Chạy review cả khi có lỗi. Chỉ VERIFIED PASS đầy đủ mới duyệt.
