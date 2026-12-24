---
name: discover
description: Chọn đường khả thi
---
# Chọn đường khả thi · V0.2.1

- Đầu vào — prompt, chi phí, quyền, tài nguyên.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Chặn chuyển dữ liệu hoặc phí ngoài trước probe. Thử mẫu đúng loại. Ghi phiên bản, thời gian, tài nguyên, lượt gọi và quota UNKNOWN nếu ẩn. So chất lượng, tốc độ và quyền sửa, ưu tiên native đủ điều kiện.
- Đầu ra — capability-log.json.
- Kiểm — Mở mẫu thật, kiểm lại khi đổi môi trường. R7 mặc định NOT_TESTED, ảnh hay sync biên độ không chứng minh bốn hướng mở rộng.
- Dừng khi hết quota mà thiếu đường hợp lệ hoặc cần R7.
- Chỉ đổi công cụ khi vẫn giữ đúng đối tượng và bản nguồn bắt buộc.
- Trước chọn công cụ, tách đối tượng có thật, bản do người dùng chỉ định, dữ kiện phải dẫn nguồn và phần sáng tạo. Tìm bằng công cụ phù hợp, ưu tiên nguồn chính chủ và so bản in, ngôn ngữ, thời điểm. Chỉ tải từ nguồn hợp lệ. Kiểm danh tính và nội dung. Ghi thông tin quyền nếu có. Không yêu cầu giấy phép để thử nội bộ. Nếu truy xuất hỏng, thử nguồn khác cho cùng đối tượng hoặc ghi BLOCKED. Không tạo vật thay thế.
- So các phương án đủ yêu cầu và thực sự khả dụng. Ghi lý do chọn, phần loại và chi phí phát sinh. Ưu tiên native khi tương đương. Không mặc định chọn phương pháp phức tạp. Đọc v2/README.md mục Chọn cách làm.
- Nếu mẫu dùng để học nhịp hoặc cách kể, kích hoạt [reference-study](../reference-study/SKILL.md). Tách riêng khỏi nguồn đưa lên hình. Chạy [reference.py scan](../../Reference.md) trên toàn tác phẩm trước khi soi đoạn. Kiểm thời lượng, chương, mẫu hình rải đều và mẫu lời ở nhiều đoạn. Chốt `macroEssence`, `requiredAssets` và `feasibilityVerdict`. Chỉ miễn quét cho phim ngắn độc lập theo hướng dẫn. Review phim, anime hoặc nội dung dựa vào cảnh thật phải có tư liệu riêng đã đối chiếu. Nếu thiếu, ghi BLOCKED và xin bản nguồn hoặc xác nhận trích nội bộ còn thiếu. Không tự thay bằng vật minh họa, kể cả khi dựng thử. Chuyển sang Board khi đã duyệt khả thi. Nếu chỉ cần phân tích, trả đường dẫn nội bộ và dừng. Không đưa nhánh này vào brief không có mẫu.
