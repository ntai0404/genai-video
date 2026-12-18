---
name: audio
description: Giữ rõ lời
---
# Giữ rõ lời · V0.2.1

- Đầu vào — brief và cue.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Chốt take trước timeline. Nghe từng người theo dấu, nhịp, cảm xúc. Trộn stem có giảm nhạc dưới giọng. So nghỉ trên stem với miệng khi thấy người nói.
- Đầu ra — take, stem, mix, phụ đề được yêu cầu.
- Kiểm — Nghe master, đo sync, đỉnh, loudness, vùng chữ. Im lặng bỏ tạo tiếng.
- Dừng khi câm ngoài ý muốn hoặc sai dấu.
- Thay thế — dùng thu âm được phép.
- Phân biệt bản ghi gốc và giọng diễn mới. Không dùng TTS thay bản thu bắt buộc. Ghi nguồn từng take và stem sau trộn, kèm thông tin quyền nếu có. So âm thanh master với nguồn theo cue và offset mẫu 48 kHz. Xác nhận người nói, lời, phiên bản, điều kiện phát biểu, SRT và chữ hiển thị bằng nghe và xem trực tiếp.
