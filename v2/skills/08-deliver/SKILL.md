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

## Chuẩn bị đăng khi được yêu cầu

1. Sau `deliver` chọn đúng thư mục `revisions/<revision>/variants/<variant>` và đối chiếu hash với biên bản bàn giao. Chạy [publish_pack.py theo hướng dẫn](../../Publish.md) với mã băm manifest nếu có. Dừng khi thiếu bằng chứng, sai phiên bản công cụ hoặc Gate hiện hành từ chối.
2. Chọn đoạn theo lời và hình, chừa đủ khoảng nghe ở hai đầu. Ưu tiên `blur` cho chữ, màn hình và toàn cảnh. Chỉ dùng `crop` khi `focusX` giữ được chủ thể trong cả đoạn. Chọn 2–3 khung rõ, xem trước từng ảnh ngang và dọc để tránh đè mặt, nhãn gốc hoặc chi tiết quan trọng.
3. Viết hoặc duyệt 2–3 cặp tiêu đề và mô tả tiếng Việt sát với nội dung từng bản. So thẻ, các mốc cảnh, nguồn và ghi công. Không bịa thông tin khi thiếu văn bản. Đọc cảnh báo cắt giữa câu và nghe toàn bộ bản dọc. Đối chiếu chữ gắn hình với SRT và lời nói, tránh bật cả hai lớp khi đăng.
4. Giao đường dẫn tương đối trong gói mới dưới `runs/`, kèm liên kết xem MP3 và thông số AAC của bản dọc. Ghi riêng Gate của master và việc kiểm tra bản dẫn xuất. Giữ `HOLD_BEFORE_PUBLIC_UPLOAD` cho `NOT_ASSESSED` hoặc `UNKNOWN` và liệt kê các mục chủ kênh cần xác nhận. Dừng trước khi đăng. Không dùng OAuth, API nền tảng hoặc push media.
