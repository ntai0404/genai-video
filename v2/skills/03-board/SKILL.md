---
name: board
description: Duyệt nhịp
---
# Duyệt nhịp · V0.2.1

- Đầu vào — brief, take nháp nếu có.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Ánh xạ ý sang ID shot, góc, hướng, hành động, continuity và cue. Xem nháp, nghe thử nếu có tiếng và ghi mốc cùng người duyệt.
- Đầu ra — storyboard.md và preview.
- Kiểm — Đối chiếu từng ý với hình và tiếng.
- Dừng khi chưa duyệt.
- Thay thế — bảng phân cảnh tĩnh kèm tiếng nháp nếu cần.
- Đặt shotAssets theo s1, s2… và cue cho từng lần dùng. Chốt vùng, hướng, đoạn nguồn, ID và điều kiện nghĩa của lời/chữ. So animatic với bản chuẩn ngoài storyboard. Ghi quyết định và mốc xem nghe trong preview-review.json, gọi approve không kèm câu nhận xét. FAIL hay BLOCKED thì dừng.
- Một shot có thể đủ. Chọn nháp phù hợp, chỉ nghe khi có tiếng. Nêu đoạn giữ nguyên có chủ đích theo frame. Duyệt trước thao tác, diễn xuất hoặc chuyển động khó nhất khi có.
- Khi có [nghiên cứu mẫu](../reference-study/SKILL.md), kiểm `reference.py verify`. Đọc `principles` và `phases` của blueprint. Viết storyboard riêng theo brief, căn thời lượng theo lời đã thu, độ đọc và khoảng đọng. Không co giãn đồng loạt theo bảng frame gốc. [Gắn danh sách cách ly](../../Reference.md#bind) trước preview. Giữ trường `reference` qua các bản sửa và không nhập tệp nghiên cứu vào job.
