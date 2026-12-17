# Cà phê đắng quá à?

[Video dọc có thoại](social.mp4) · [Video ngang im lặng](wide.mp4) · [Mốc kiểm tra](evidence.json) · [Vùng chữ](bounds.json)

**VERIFIED** · Cùng một mẹo bếp với bốn nhịp. Cốc cà phê nhăn mặt, nhận một chút muối, được khuấy và cười khi nếm lại. Thay vì cắt giữa ảnh ngang, [cafe.js](cafe.js) sắp chữ trên cốc cho bản dọc, bên trái cốc cho bản ngang. Dùng Canvas 2D vẽ lại hạt, thìa, hơi nước và mắt theo giây. Cùng bố cục thời gian, hai cách xuất độc lập.

| Giây | Chữ chính | Diễn biến và tiếng bản dọc |
|---|---|---|
| 0–5 | Cà phê đắng quá à? | Cốc nheo mắt, bật âm ngắn và đọc câu hỏi ở 0,55 s |
| 5–10 | Thử một nhúm muối | Muối rơi, câu thứ hai ở 5,45 s, âm hạt cao |
| 10–13 | Khuấy thật đều | Thìa đảo vòng, chạm sứ, câu thứ ba ở 10,45 s |
| 13–16 | Giờ thì nếm lại! | Trở về vàng, cốc cười và nhạc kết |

## Tái tạo local

Chạy từ studies/03 bằng Python 3.11, Playwright với Chromium, NumPy, SciPy, FFmpeg và ffprobe. Bản ngang dùng GiveMotion 0.1.9 đã cài tại gốc project. Cần font Segoe UI Black và [ba WAV c1–c3](../01/voice/voice.json) 48 kHz. Không dùng tài khoản, API hoặc asset online. Dùng thư mục chạy mới hoặc sao lưu đầu ra trước khi tái tạo.

```powershell
python make.py --proof
# Xem các JPEG tại ../../runs/coffee
python make.py
Push-Location ../../runs/coffee
node ../../node_modules/givemotion/src/cli.js render index.html -o wide.mp4 --workers 1
if ($LASTEXITCODE -eq 0) { Copy-Item wide.mp4 ../../studies/03/wide.mp4 }
Pop-Location
python audio.py
python qa.py
```

[make.py](make.py) nạp Canvas trực tiếp bằng Playwright và chuyển PNG vào FFmpeg cho bản 720×1280. Cùng script tạo HTML tự chứa cho gm.onFrame bản 1280×720. [audio.py](audio.py) tổng hợp hợp âm phím, bass, trống, tiếng hạt và tiếng thìa bằng sóng và nhiễu với seed 36, giảm nhạc dưới thoại rồi ghép AAC. Đây là thử nghiệm trong workspace, không chạy CLI V0.1 vì đầu ra ngoài R9.

## Kiểm tra

- **VERIFIED** · Bản nháp chữ cao làm dấu chạm nhãn. Đã nâng nhãn và thu nhỏ chữ. Khi đo lại TextMetrics với ma trận transform trên 384 mốc, mép chữ nằm trong vùng dọc x=54–590, y=140–1030 và ngang x=64–1216, y=36–684. Vùng này được chọn cho thử nghiệm và chỉ áp dụng chữ. Thanh nhịp trang trí ở dưới vùng dọc.
- **VERIFIED** · [qa.py](qa.py) giải mã đầy đủ hai MP4, H.264, mỗi bản 16 s 24 fps 384 hình. Ba sai khác trung bình RGB lớn nhất giữa frame kế tiếp khi thu về 64×64 rơi đúng frame 120, 240 và 312 ở cả hai. Xem [12 khung dọc](social.jpg) và [12 khung ngang](wide.jpg) gồm hai phía của mỗi điểm cắt. Cốc đổi biểu cảm, hạt rơi, thìa vào ra, chữ đọc được và không đè lên nhân vật.
- **VERIFIED** · Đã nghe toàn bộ bản dọc qua âm mono 16 kHz trích từ file cuối. Ba câu tiếng Việt nghe rõ nhưng ngắn, giọng đọc nhanh, nhạc và tiếng thìa tách được. Mức −16,9 LUFS, true peak −5,0 dBTP. Đối chiếu từng WAV gốc với AAC giải mã mono 48 kHz trong cửa sổ ±250 ms, cả ba đỉnh tương quan lệch 0 sample. Đây là lời dẫn ngoài hình. Cốc đổi biểu cảm, không nhép theo câu.
- **INFERRED** · So với [clip dọc 05](../../survey/05/actor.mp4), cách này dễ đổi tỷ lệ vì tiêu đề độc lập vị trí cốc và có lời dẫn riêng. Chưa có dữ liệu người xem chứng minh tăng tương tác.
- **NOT_TESTED** · Vùng che giao diện TikTok, Reels, Shorts trên từng máy, hiệu quả sau nén lại, retention, tính ổn định khi thay font, khẩu hình và kết quả nếm thực tế.
