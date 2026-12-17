# Bốn giờ sáng · PoC 02

[Phim](harbor.mp4) · [Khung hình](harbor.jpg) · [Phụ đề](harbor.srt) · [QA](checks.json)

**VERIFIED · Phương pháp.** Phim dựng minh họa, không phải ghi hình một sự kiện có thật. Một lần gọi image_gen native tạo [bốn ảnh](sheet.png) từ cùng brief cảng cá Việt Nam, ánh đèn thực dụng, xanh đậm trước bình minh tới sắc đồng lúc mặt trời mọc. [FFmpeg](cut.py) lấy nét từ mờ sang rõ, dựng năm shot 0–4 s cảng, 4–7,5 s bàn tay, 7,5–10 s mặt nước quay thật, 10–13 s cá trên đá, 13–18 s người quay lưng. Tựa cuối đặt riêng sau câu thứ ba. Không dùng trình duyệt để render.

**VERIFIED · Nguồn ngoài.** [Water surface.webm của 17davidsons](https://commons.wikimedia.org/wiki/File:Water_surface.webm), [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Lần tải nguồn bị ngắt sau phần đầu. Đã lấy đủ 3 giây đầu, bỏ âm, cắt ngang, đổi kích thước và fps. [Trích đoạn dùng để dựng](water.mp4) SHA-256 e14f5e7f96057a82fd354067f52da772a730907ce908c8660c6a3bee806ff70c giải mã đủ 72 frame, chỉ dùng 60. Không cần tải lại WebM. Đoạn này không chứng minh vị trí địa lý của cảnh.

**VERIFIED · Tái dựng.** Trong studies/02 với Python, NumPy, SciPy, FFmpeg 8 có libass, drawtext, ffprobe và Segoe UI trên Windows. Dùng [WAV từ PoC 01](../01/voice/README.md) và [nhạc, hiệu ứng, cue](../01/score.py). Các lệnh xuất lại tệp cùng tên.

```powershell
$env:PYTHONUTF8='1'
python cut.py
python -O ../01/check.py
ffmpeg -v error -y -i harbor.mp4 -vf 'fps=1,scale=336:-2,tile=3x6' -frames:v 1 harbor.jpg
ffmpeg -v error -y -ss 16.8 -i harbor.mp4 -vf 'crop=540:84:370:636' -frames:v 1 title.png
```

**VERIFIED · QA.** Đã xem mẫu từng giây và nghe hết AAC sau giải mã. 18 s 1280×720 24 fps, 432 frame, AAC stereo 48 kHz. Ba câu rõ trên nền âm trầm, câu giữa gấp. Tương quan với stem tại ba mốc lệch 0 sample. [Negative tests](../01/check.py) phát hiện bốn độ lệch tiêm vào. [Khung ban đầu](before.jpg) cắt đỉnh đầu. Đã hạ nhân vật và tăng sáng mặt nước. Phóng riêng tựa phát hiện [lỗi chữ Ờ](title-before.png), đổi Georgia sang Segoe UI và [kiểm lại](title.png).

**INFERRED · So sánh.** So với [các đối chứng §4](../../TECHNICAL_REVIEW.md), dùng gần–xa như đoàn tàu 0kncn, chuyển lạnh–ấm như cảnh thuyền zodchiii. Người duyệt độc lập thấy chiều sâu ở lớp tàu gần, đèn, sương và núi, chưa chắc đôi tay thuộc cùng người ở cuối. Insert nước khá trừu tượng. Hình chân thực nhưng 4/5 shot là ảnh tĩnh. Cần footage quay động tác vá lưới để đánh giá chuyển động chân thực. **NOT_TESTED** về video AI native, chuyển động tay liên tục, đồng nhất người qua nhiều camera.
