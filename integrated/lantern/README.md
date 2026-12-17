# Nhờ gió về trời

[Phim 36 giây](Nho-gio-ve-troi.mp4) · [36 khung hình](qa/film.jpg) · [QA](qa/checks.json) · [Âm thanh](audio/README.md)

Một ngôi sao rơi xuống bến gỗ. Cáo giấy hứa đưa sao về, dù chính nó cũng không biết bay. Khi gió nổi lên, cả hai chạy đến cuối cầu. Ở trên mây, sao nhận ra các chị trong chòm sao còn thiếu một điểm sáng.

Đây là thử nghiệm độc lập trong genai-video. V0.1 chỉ duyệt video im lặng dài 15–30 giây. Không chạy lệnh verify V0.1 để chứng nhận phim này. Không có thay đổi trong SPEC, source sản phẩm hoặc dependency của project.

## Nhịp phim

| Giây | Cỡ cảnh và hành động | Âm thanh |
|---|---|---|
| 0–5 | Toàn cảnh bến. Sao rơi, nảy lên, cáo nhìn theo. | Dư âm biển, chuông chạm bến ở 1,6 s, lời của sao |
| 5–10 | Cận mặt cáo. Sao vòng qua đầu tìm đến đuôi. | Cáo bảo sao bám đuôi |
| 10–14,7 | Toàn cảnh cầu trên vực. Cáo chạy lấy đà. | Tiếng chân và câu hỏi của sao |
| 14,7–18 | Cận cảnh khăn, tai và mắt, gió kéo tới. | Cáo giải thích, gió lớn dần |
| 18–20,5 | Góc rộng. Cáo nhún, duỗi chân và nhảy. | Âm trầm và luồng gió ở 18,5 s |
| 20,5–27 | Máy bám ngang biển mây. Hai nhân vật lướt qua. | Nhạc mở rộng, sao nhận ra các chị |
| 27–36 | Lùi xa. Sao bay vào vị trí khuyết, hiện tên phim. | Chuỗi chuông, lời tạm biệt, nốt cuối ở 34 s |

## Quy trình

1. Codex viết kịch bản, nhịp 7 shot và lời thoại. Chọn hai giọng tiếng Anh có sẵn trên Windows và phụ đề Việt gắn trong hình. Xem [lời gốc](audio/lines.json), [mốc đo](audio/timing.json) và mảng lines trong [film.js](film.js).
2. GPT Image native tạo riêng [bến](pier.png), [cầu](cliff.png), [biển mây](sky.png). Brief chung là bối cảnh anime vẽ gouache ngang 16:9, chạng vạng xanh chàm, viền lam, ánh vàng, không nhân vật hoặc chữ. Bến trải ngang, cầu kết thúc ở giữa khung, bầu trời có dải ngân hà. PNG gốc là đầu vào chuẩn để dựng lại offline.
3. [fox.js](fox.js) dựng một cáo giấy duy nhất bằng các mặt màu và hệ tọa độ tương đối. Đầu, tai, mắt, miệng, khăn, đuôi và chân có chuyển động riêng. [film.js](film.js) điều khiển tư thế, quỹ đạo, nguồn sáng, sao, hạt gió, phụ đề và cắt cảnh theo giây. Nền được đặt trong khung máy, không uốn ảnh để giả chuyển động cơ thể.
4. Subagent âm thanh dựng riêng sáu câu thoại bằng Windows SAPI, soạn nhạc và tổng hợp SFX bằng NumPy/SciPy. Codex ghép, kiểm tra hình và nghe lại từng đoạn từ AAC.
5. Áp dụng cách tách hình và âm từ [03](../../survey/03/audit.md), tư thế lặp từ [04](../../survey/04/audit.md), Canvas theo thời gian từ [05](../../survey/05/audit.md) và cách phối nhạc theo cảnh từ [06](../../survey/06/audit.md). [Các case 07](../../survey/07/index.json) gợi ý hành trình anime qua nhiều không gian và nhạc viết bằng code. Không dùng media, model Fable hay runtime của các repo tham khảo.

## Dựng lại

Chạy từ thư mục này với Python 3.11, Playwright Python và Chromium đã có, FFmpeg, ffprobe, NumPy, SciPy và font Segoe UI, Georgia. Các lệnh ghi lại output cùng tên. Không cần tạo lại ảnh hoặc TTS. Nếu cần sửa nhạc, chạy `python -B score.py` trong audio trước.

```powershell
python render.py --proof
# Xem qa/preview.jpg trước khi render
python render.py
python finish.py
ffmpeg -v error -y -ss 23 -i Nho-gio-ve-troi.mp4 -vf "fps=5,scale=284:160,tile=3x4" -frames:v 1 qa/flight.jpg
```

[render.py](render.py) nhúng asset vào [stage.html](stage.html) trong bộ nhớ, chặn HTTP và chụp Canvas 24 mẫu mỗi giây. Bước này tránh lỗi tainted canvas của URL file. FFmpeg ghi silent.mp4. [finish.py](finish.py) ghép AAC stereo từ audio/mix.wav, giải mã cả phim, lấy mẫu hình và âm từ MP4 cuối. Xem [stream](qa/probe.json), [loudness](qa/loudness.txt) và [âm thanh mono để kiểm tra](qa/listen.wav).

## Giới hạn

Phim theo phong cách anime với nhân vật gấp giấy 2D nhìn ngang và phông vẽ tĩnh. Bước chân dùng chu kỳ, chưa khóa bàn chân theo mặt đất. Sao chuyển động cạnh đuôi, không có ràng buộc tiếp xúc vật lý. Miệng mở theo khoảng thoại, chưa phân tích âm vị. Giọng tổng hợp nghe hơi máy. Không có đo lường mức tương đương với video Fable. Việc tái dựng có thể lệch từng pixel hoặc byte khi đổi font, trình duyệt, giọng hệ thống hoặc codec.
