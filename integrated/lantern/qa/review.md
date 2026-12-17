# Kiểm tra MP4 giao ngày 17/12/2026

Đối chiếu [checks.json](checks.json) với Get-FileHash cho cùng SHA-256 c8cdb0c6a4d0758f06c8be97f0108bc051c772b6073e98363a6bfde90ddd05c4. H.264 1920×1080, 24 fps, AAC stereo 48 kHz, 36 s, 21.137.217 byte. FFmpeg giải mã 864 hình, không cặp liên tiếp trùng toàn bộ khi thu về luma 160×90. Chỉ số này không đánh giá độ tự nhiên.

Xem [mỗi giây một mẫu](film.jpg). Ba bối cảnh phân biệt được. Cáo giữ màu đỏ, má kem, khăn xanh và chuông, chạy tới mũi cầu, duỗi chân khi nhảy và ngẩng nhìn sao tách ra. Đọc được phụ đề Việt. [Cú nhảy](leap.jpg) đã hạ độ cao sau preview. Đoạn 23–25 s ở [lần đầu](flight-before.jpg) cắt chóp tai. Đã giảm tỷ lệ nhân vật và đổi đường bay. [Lần cuối](flight.jpg) còn khoảng trống phía trên và thấy sao ở đuôi. Kiểm bằng mẫu theo thời gian, không xem thủ công toàn bộ 864 hình.

Nghe [0–12](a0.wav), [12–24](a1.wav), [24–36](a2.wav) từ MP4 cuối. Chuông khi sao chạm bến, bước chân, tiếng gió lên sau câu thứ tư, dãy chuông khi chòm sao hiện và âm cuối nhỏ dần. Sáu câu rõ, hai giọng phân biệt được, phát âm còn cơ học. [Đo](loudness.txt) −16,7 LUFS, true peak −2,9 dBTP. So tương quan cửa sổ 1 s từ đầu mỗi cue giữa bản mix và AAC giải mã mono 16 kHz, tìm trong ±100 ms, cả sáu đạt cực đại tại 0 ms. Phép đo xác nhận mux giữ thời điểm bản mix, không xác nhận khớp môi từng âm vị.
