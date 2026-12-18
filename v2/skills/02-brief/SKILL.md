---
name: brief
description: Chốt ý đồ
---
# Chốt ý đồ · V0.2.1

- Đầu vào — prompt nguyên văn và kết quả dò.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Xác định khán giả, phần bắt buộc và tự do. Lập profile từng biến thể, thử encode mẫu, ghi lý do mặc định. Băm font, media và take.
- Đầu ra — brief.json và asset-manifest.json.
- Kiểm — So tỉ lệ, FPS, ngân sách và quyền kể cả dữ liệu sinh trong phiên.
- Dừng khi mâu thuẫn về đối tượng, thiếu nguồn bắt buộc hoặc chưa xác minh được danh tính.
- Thay thế — đổi công cụ giữ nguyên đầu ra.
- Trong settings.json mỗi ID required cần đúng một grounding với mode authentic, supplied, citation hoặc creative, asset và shot. Với vật có thật mặc định authentic. Ghi dấu hiệu bất biến, hash, phiên bản và phép đổi cho từng lần dùng. Kiểm channel độc lập với origin. Tệp người dùng có thể do AI sinh. Ghi nguồn bắt buộc. Verdict tài nguyên đánh giá danh tính. Giấy phép, căn cứ và ghi công lưu khi có, không suy quyền công bố từ nguồn. Đọc contracts.grounding và permitted.
- Khai language và phần thực sự cần nghe, đọc, quan sát. Chỉ ghi minimumKbps theo yêu cầu. Tách tiêu chí phải xem nghe đồng thời ở tốc độ thường với quan sát từng mốc.
