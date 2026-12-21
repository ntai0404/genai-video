---
name: audio
description: Giữ rõ lời
---
# Giữ rõ lời · V0.2.1

- Đầu vào — brief và cue.
- Khi được phép tạo lời Việt mới và có VieNeu v3 Turbo, tra [bảng thử 25 giọng theo vai](../../../studies/voice-casting/README.md). Ưu tiên giọng người dùng chỉ định. Nếu chưa chỉ định, chọn theo cách diễn và thời gian cảnh, thử câu khó nhất rồi nghe lại chữ đầu, dấu, số và tên riêng. Bảng chỉ gợi ý ứng viên cho cấu hình đã thử.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Nếu có lời, chốt take trước timeline. Nghe từng người theo dấu, nhịp, cảm xúc. Nếu có nhạc dưới lời, kiểm độ rõ và giảm nhạc khi cần. So nghỉ trên stem với miệng khi thấy người nói.
- Đầu ra — take, stem, mix, phụ đề được yêu cầu.
- Kiểm — Nghe master, đo sync, đỉnh, loudness, vùng chữ. Im lặng bỏ tạo tiếng.
- Dừng khi câm ngoài ý muốn hoặc sai dấu.
- Thay thế — dùng thu âm được phép.
- Phân biệt bản ghi gốc và giọng diễn mới. Không dùng TTS thay bản thu bắt buộc. Ghi nguồn từng take và stem sau trộn, kèm thông tin quyền nếu có. So âm thanh master với nguồn theo cue và offset mẫu 48 kHz. Xác nhận người nói, lời, phiên bản, điều kiện phát biểu, SRT và chữ hiển thị bằng nghe và xem trực tiếp.
- Chỉ thiết lập các track cần dùng. Cho phép mix mono hoặc stereo 48 kHz, chỉ lời, tiếng hiện trường, nhạc riêng hay không có âm thanh. SRT rời không cần font. Chỉ kiểm miệng khi liên quan. So hai kênh của master stereo với mix.
