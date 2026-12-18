---
name: brief
description: Chốt ý đồ
---
# Chốt ý đồ · V0.2.1

- Đầu vào — prompt nguyên văn và kết quả dò.
- Điều kiện — đọc được đầu vào và có quyền dùng trong phạm vi job.
- Thao tác — Xác định khán giả, phần bắt buộc và tự do. Lập profile từng biến thể, thử encode mẫu, ghi lý do mặc định. Băm font, media và take.
- Đầu ra — brief.json và asset-manifest.json.
- Kiểm — So tỉ lệ, FPS, ngân sách và quyền kể cả dữ liệu sinh trong phiên.
- Dừng khi mâu thuẫn hoặc quyền thiếu.
- Thay thế — đổi công cụ giữ nguyên đầu ra.
- Trong settings.json mỗi ID required cần đúng một grounding với mode authentic, supplied, citation hoặc creative, asset và shot. Với vật có thật mặc định authentic. Ghi dấu hiệu bất biến, hash, phiên bản và phép đổi cho từng lần dùng. Kiểm channel độc lập với origin. Tệp người dùng có thể do AI sinh. Chỉ cấp quyền khi có căn cứ, phạm vi và quyền gói nguồn. Đọc contracts.grounding và permitted.
