# Ngày con đi · 01

[MP4](anime.mp4) · [Mỗi giây một ảnh](anime.jpg) · [Mốc thời gian](timeline.json) · [Kết quả](checks.json) · [Giọng Việt](voice/README.md)

**VERIFIED.** 20 s, 480 khung, 1280×720 H.264 24 fps, AAC stereo 48 kHz. Một cô gái nhận tin thi đỗ, tìm ảnh bố trong lá thư, bước đi khi mưa hửng. 0–3,5 s nghiêng, 3,5–7,5 s chính diện, 7,5–10 s ảnh kỷ niệm, 10–13,7 s ngập ngừng, 13,7–18 s ngước lên rồi hai bước chân. Một lần gọi image_gen native tạo [bốn cel](sheet.png) cùng brief cô gái trưởng thành tóc bob, kẹp cam, áo mưa xanh, ga tàu từ mưa lạnh đến hửng nắng. Không gọi AI khi dựng lại. [cel.js](cel.js) giữ nguyên bề mặt tranh, thêm mí, miệng, nước mắt, mưa, ánh sáng và rig chân riêng. Đây là hoạt hình giới hạn. Chưa có chuyển đầu liên tục, dáng toàn thân và khẩu hình âm vị.

**VERIFIED.** Trong thư mục này, chạy PowerShell với Python 3.11, Playwright + Chromium, NumPy, SciPy, FFmpeg/ffprobe, Segoe UI và Georgia như môi trường §2. Lệnh ghi lại output.

```powershell
$env:PYTHONUTF8='1'
python score.py
python render.py
python -O check.py
ffmpeg -y -v error -i anime.mp4 -vf "fps=1,scale=310:-2,tile=4x5" -frames:v 1 anime.jpg
ffmpeg -y -v error -i anime.mp4 -vf "select='between(n,104,115)',crop=192:86:514:468,tile=4x3" -frames:v 1 mouth.jpg
ffmpeg -y -v error -ss 18 -i anime.mp4 -vf "fps=6,scale=256:144,tile=4x3" -frames:v 1 feet.jpg
```

**VERIFIED · Chỉnh sửa.** [score.py](score.py) dùng WAV đã chốt, tạo nhạc và hiệu ứng từ dao động, nhiễu lọc và ducking. [Edit](edit.json) chèn 14.400 sample sau “Bố ơi”, kéo cuối câu từ 5,25125 tới 5,55125 s. Phụ đề kết thúc sau lời 0,8 s. Không tái sinh tranh, các câu sau giữ mốc. [Miệng 104–115](mouth.jpg) khép ở 107–112 rồi mở lại. Tái encode toàn phim. Không tuyên bố render gia tăng.

**VERIFIED · Negative testing.** [check.py](check.py) giải mã MP4 thật, so stem với mono AAC trong ±250 ms, ngưỡng tương quan 0,40 và sai số 1.000 sample. Ba cue khớp 0 sample. Trên PCM giải mã thay thành phần thoại bằng tín hiệu trễ/sớm ±4.000 và ±7.200 sample. Cả 12 phép đo phát hiện đúng dấu và độ lệch. Kiểm riêng dữ liệu âm thanh câm, khung đen, cảnh tĩnh hoặc im lặng có chủ ý, hash sai, timing thiếu, phụ đề cũ, miệng mở khi nghỉ và hộp tai vượt biên. Lấy frame 23,5 s phim cáo từ baseline, thử cắt tại hàng đỏ đầu tiên. Phép kiểm riêng màu này không nhận diện tai tổng quát. FFmpeg thực sự trả lỗi với encoder giả. Các ca âm tính khác là fixture trong RAM. Chạy dưới -O, không dùng assert làm điều kiện. Chỉ commit bản đạt.

**VERIFIED · Creative QA.** Reviewer độc lập không đọc source nhận ra cùng người ở ba góc, hiểu cốt truyện qua 20 mẫu, không thấy trượt chân rõ. Chê lặp nét mặt và bước chân quá phẳng ở [bản đầu](before.jpg). Đã thêm mưa, phản chiếu, chỉnh hạt nước và ánh sáng. [Bản sửa](feet.jpg) có chân trụ và hai lần tiếp đất, vẫn cách điệu hơn phông. Đã xem lại mẫu và nghe hết MP4 sau sửa. So với noisyb0y1 §4 của review, cả hai dùng vật kỷ niệm và thay cỡ cảnh, bản này có phản ứng miệng và mắt nhưng ít thay đổi không gian. **INFERRED.** Nên thêm cel chuyển ở đoạn lặp. Duyệt mù do agent thực hiện, không phải khảo sát khán giả.

**VERIFIED · Regression riêng.** Git archive 06139c9 lấy package.json, package-lock.json, tsconfig.json, src, test, examples và poc/gm/index.html vào thư mục trống dưới runs. npm ci --ignore-scripts --no-fund --no-audit, npm run build, node --test dist/test/properties.test.js dist/test/pipeline.test.js đạt [18/18](regression.txt). node test/repeat.mjs trả 5 warnings, 13 frame snapshot, PASS R8.5 hai lần 24 s 1920×1080 30 fps. Không thay đổi baseline.

**VERIFIED · Kiểm hình môi.** Nghe “Bố ơi” từ 3,75 s đến 4,42 s và xem [16 frame số 90–105](viseme.jpg) theo thứ tự trái sang phải. Miệng khép ở 90, mở rộng ở 92, thu tròn ở 94–95, lại mở ở 98–99. Đối chiếu [cel.js](cel.js), độ rộng phụ thuộc cos(23t), không có ánh xạ nguyên âm. Đánh giá đạt nhịp nói/nghỉ, chưa đạt kiểm soát viseme. Có thể lấy cùng mẫu bằng FFmpeg với bộ lọc select='between(n,90,105)',crop=192:86:514:468,tile=4x4.
