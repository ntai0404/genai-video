---
name: audio
description: Giữ rõ lời
---
# Giữ rõ lời · V0.2.1

- Đầu vào — brief và cue.
- Với lời Việt mới được phép sáng tạo, mặc định dùng [VieNeu v3 Turbo](../../VieNeu.md) qua [local_voice.py](../../local_voice.py) khi môi trường đã sẵn sàng. Tra [25 giọng](../../../studies/voice-casting/README.md) và [casting.json](../../../studies/voice-casting/casting.json). Ưu tiên vai được chỉ định, nghe thử câu khó. Dấu † cần kiểm kỹ âm đầu và âm cuối.
- Từ thư mục job, thu danh sách `lines.json` ở speed 1. Từ điển chung `--dict` được ghi đè bởi `phoneme_dict.json` của job rồi `phoneme_dict` của câu. So phonemes và nghe A/B, tránh để tag diễn xuất lọt vào SRT. Không dùng style. Mỗi vai có thể có thông số riêng.
- Khi cần giọng riêng, chỉ `--enroll` sau khi xác minh hash nguồn, quyền sao giọng và đồng ý đúng phạm vi. Hồ sơ ở `runs/local-acting/private-voices`, ngoài SDK và ngoài gói giao. Thiếu xác nhận thì dừng phần sao giọng. Khi thiếu VieNeu, chỉ chọn [Piper](../../take.py) nếu một giọng đáp ứng brief.
- Nghe từng WAV 48 kHz mono PCM16 và từ chối câu hụt chữ. Trước preview, `--retry id1 id2` chỉ thu lại các câu chỉ định. `--align` tạo cue Rhubarb tùy chọn. Kiểm lại cue, nhạc, phụ đề, bản trộn và ghi nguồn theo WAV mới. Sau preview, lập revision mới. Giữ `voice.json`, các WAV và từ điển job để kiểm lại.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Nếu có lời, chốt take trước timeline. Nghe từng người theo dấu, nhịp, cảm xúc. Nếu có nhạc dưới lời, kiểm độ rõ và giảm nhạc khi cần. So nghỉ trên stem với miệng khi thấy người nói.
- Đầu ra — take, stem, mix, phụ đề được yêu cầu.
- Kiểm — Nghe master, đo sync, đỉnh, loudness, vùng chữ. Im lặng bỏ tạo tiếng.
- Dừng khi câm ngoài ý muốn hoặc sai dấu.
- Thay thế — dùng thu âm được phép.
- Phân biệt bản ghi gốc và giọng diễn mới. Không dùng TTS thay bản thu bắt buộc. Ghi nguồn từng take và stem sau trộn, kèm thông tin quyền nếu có. So âm thanh master với nguồn theo cue và offset mẫu 48 kHz. Xác nhận người nói, lời, phiên bản, điều kiện phát biểu, SRT và chữ hiển thị bằng nghe và xem trực tiếp.
- Chỉ thiết lập các track cần dùng. Cho phép mix mono hoặc stereo 48 kHz, chỉ lời, tiếng hiện trường, nhạc riêng hay không có âm thanh. SRT rời không cần font. Chỉ kiểm miệng khi liên quan. So hai kênh của master stereo với mix.
