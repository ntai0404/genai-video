# Học cách dựng từ video mẫu · V0.2.1

Dùng [reference-study](skills/reference-study/SKILL.md) khi brief cần học cách dẫn chuyện, bố cục, nhịp hoặc thiết kế âm thanh của **một mẫu**. Trường hợp được yêu cầu dùng một đoạn phim cụ thể trong sản phẩm, hãy xác minh nguồn đó và đi theo [Montage](Montage.md) ngay từ đầu. Không dùng lại một tệp đã cách ly.

`reference.py` đo tín hiệu tại máy. Agent dùng khả năng nhìn và nghe sẵn có để kiểm giả thuyết, rút quy luật và lên kế hoạch riêng. Không tự gọi API, tải phụ đề, chạy OCR, phân loại tác giả hay làm phim từ ảnh cắt ra. Phần đo có thể hoàn thành trước khi có người hoặc agent đủ khả năng duyệt. Khi người dùng chỉ cần phân tích, dừng sau `review` và `verify`.

## 1. Chuẩn bị

Chạy PowerShell từ gốc project, dùng Python 3.11 x64 và FFmpeg, ffprobe trên PATH. Đã kiểm trên Windows với Python 3.11.9 và FFmpeg 8.0.1. Giữ môi trường phù hợp đã có theo [hướng dẫn gốc](../README.md). Chỉ tạo mới thư mục còn thiếu, dừng nếu lệnh có mã thoát khác 0.

```powershell
$repo = (Get-Location).Path
$tool = Join-Path $repo 'v2/reference.py'
if (!(Test-Path runs/video-env/Scripts/python.exe)) {
    python -m venv runs/video-env
}
$py = (Resolve-Path runs/video-env/Scripts/python.exe).Path
# Với môi trường trống
& $py -m pip install --only-binary=:all: numpy==1.26.4 Pillow==12.2.0 opencv-python==4.6.0.66 scipy==1.15.3
ffmpeg -version
ffprobe -version
& $py -B $tool --help
```

Video không có luồng âm thanh dùng được ngay. Nếu có âm thanh, cần Silero VAD và đúng hai wheel sherpa-onnx 2.0.4 của pipeline thoại, kể cả khi dùng transcript rời. Có thể dùng lại nguyên bộ cài [ASR hiện có](VieNeu.md). Không cần tải giọng VieNeu, SigLIP, Chromium hoặc cài toàn bộ rea-video.

```powershell
$lib = Join-Path $repo 'runs/local-acting/asr-lib'
if (!(Test-Path $lib)) {
    & $py -m pip install --only-binary=:all: --no-compile --require-hashes --target $lib -r v2/asr-requirements.txt
}
& $py -B $tool install --fetch
# Nếu cần nhận dạng tiếng Việt, chọn bộ gồm cả Viet-ASR và PhoWhisper
& $py -B v2/local_voice.py --fetch-asr viet-asr+pho
# Kiểm tại máy sau chuẩn bị
& $py -B $tool install
```

[Lock Silero](reference-lock.json) xác định URL, 643.854 byte, SHA-256, runtime CPU và 16 kHz. Tệp đã kiểm nằm trong `runs/reference-models/silero_vad.onnx`. Có bản lưu thì dùng `install --fetch --from-dir <thư-mục-chứa-onnx>` thay cho tải mạng. Thiếu hoặc sai hash sẽ dừng. Chỉ `--fetch` và `--fetch-asr` chủ động lấy model. Các lệnh phân tích chỉ đọc tệp tại máy. Nếu chỉ dùng Viet-ASR thì có thể chuẩn bị bằng `--fetch-asr viet-asr` và chọn `--asr viet`. Các pin nằm ở [ASR](asr-lock.json), [PhoWhisper](pho-lock.json) và [wheel](asr-requirements.txt).

## 2. Đo một đoạn cục bộ

Chọn clip đủ thấy thiết lập, thay đổi và kết quả. Đặt mẫu nghiên cứu dưới `runs/`, ghi nguồn, tác giả, mốc bắt đầu và quyền truy cập trong hồ sơ cục bộ. Công cụ không tải URL. Đầu vào cần một luồng hình SDR, CFR, pixel vuông, không xoay, theo bộ kiểm của Montage. Nếu cần chuẩn hóa, giữ cả bản gốc trong danh sách cách ly bằng `--related`. Mỗi lệnh `analyze` dùng ID mới, chữ thường ASCII và số ngăn bằng dấu gạch ngang, tối đa 64 ký tự. Ví dụ dưới đây dùng tên và số frame minh họa.

```powershell
$src = 'runs/inbox/example.mp4'
& $py -B $tool analyze demo-auto $src --language vi --asr both --description 'Đoạn mở. Tìm cách đổi điểm nhìn và nhường lời cho hình.'
& $py -B $tool verify demo-auto
```

| Tùy chọn | Hành vi |
|---|---|
| `--asr pho`, `viet`, `both` hoặc `none` | Mặc định PhoWhisper với tiếng Việt khi không có bản chép. `both` lưu thêm Viet-ASR trong `audio.alternate`. Không phát hiện lời thì không chạy ASR. Mốc giờ theo cụm âm, không theo từ. |
| `--language en --transcript runs/inbox/example.srt` | SRT UTF-8 tính từ đầu **đoạn đã cắt** hoặc `.txt` không mốc. Ngôn ngữ khác không tự chọn model. Không ghép ASR với bản chép rời. VAD vẫn hoạt động khi có luồng tiếng. |
| `--related runs/inbox/original.mp4` | Lặp lại cho từng bản gốc, proxy hoặc dẫn xuất liên quan để chặn cả những tệp đó bằng SHA-256. |
| `--stems runs/inbox/stems.json` | Tùy chọn nhận lớp tách có sẵn. Không mặc định thêm bộ tách nhạc. Đường dẫn tính từ tệp JSON. Kiểm SHA nguồn, từng WAV hoặc FLAC và thời lượng khớp trong 100 ms. Đối chiếu điểm bắt đầu bằng tai vì độ dài đúng chưa chứng minh đồng bộ. |

Ví dụ cấu trúc `stems.json`. Thay các giá trị trong dấu ngoặc bằng thông tin đo thực tế và chỉ khai lớp có thật.

```json
{
  "source": "<sha256-clip>",
  "method": "<phương pháp tách và mốc đồng bộ>",
  "layers": {
    "vocals": {"file": "vocals.wav", "sha256": "<sha256-lời>"},
    "music": {"file": "music.wav", "sha256": "<sha256-nền>"},
    "effects": {"file": "effects.wav", "sha256": "<sha256-hiệu-ứng>"}
  }
}
```

### Đọc theo lớp trong `runs/reference/<id>/`

1. `VIDEO.md` v1 chứa thẻ nguồn, bản đồ và ước tính token. Xem `storyboard*.jpg`, `video/timeline.md` và `video/sound.md` trước. Mở `group-*.jpg` theo nhóm sáu cảnh. Mỗi hàng có ảnh vào, giữa, cuối và một điểm cần soi nếu có.
2. `video/shots/NN.md` trỏ đến tất cả ảnh đại diện, cả ứng viên phụ. `breakdown.json` lưu bảng đo, mốc, mật độ, đề xuất biên, thời gian thực thi và danh sách chi tiết. `signal.json` là dữ liệu theo frame. Không nạp mọi dữ liệu thô vào ngữ cảnh. `private.json` giữ đường dẫn và hash nguồn tại máy.
3. Mỗi khoảng frame `[a,b)` lấy từ a đến b−1, frame đầu là 0. Giây tính bằng FPS hữu tỉ, bỏ PTS đầu của video và bù sai khác điểm bắt đầu audio. Biên dựa vào chênh hình, histogram và mức đổi bất thường so với lịch sử ngắn. Chuyển động điểm ảnh đo trên hình thu nhỏ tối đa 360 px cạnh dài. `flowPx` là trung vị dịch x, y và độ phân tán. `nearStill` đếm cặp nội cảnh có chênh RGB trung bình dưới 1. Một cặp ảnh không đủ để suy ra kỹ thuật quay.
4. `punches` ước lượng đổi tỷ lệ bằng SIFT và phép khớp affine ở ứng viên chuyển nhanh. Xem số điểm khớp, inlier và cờ `mixed`. `outlineFrames`, `rampCandidate`, vùng chữ và vùng tương phản chỉ gợi ý nơi cần xem. Hộp `[x,y,w,h]` ở `regions` chuẩn hóa theo ảnh. Không tự nhận dạng chữ, ánh nhìn, zoom máy thật, hòa tan hay hiệu ứng.
5. Silero đo trên lớp giọng nếu có, ngược lại trên hỗn âm. `pauses` là khoảng trống giữa hai vùng nói từ 0,30 giây. ASR nghe hỗn âm theo cụm giới hạn độ dài, có thể sai hoặc thiếu từ. Mật độ lấy số đơn vị chữ phân tách trên cả đoạn và trên thời gian có giọng. Với tiếng Việt, đây là ước lượng tiếng. Không dùng làm tốc độ TTS đích. Mỗi lớp có RMS dBFS theo 100 ms, thay đổi mức và đỉnh thông lượng phổ theo 20 ms. Kiểm bằng nghe. Không suy ra một đỉnh là nhạc hay SFX cụ thể.

## 3. Sửa biên, phóng chi tiết, duyệt

Khi biên sai, chuẩn bị tệp JSON là **toàn bộ danh sách** số frame bắt đầu cảnh tiếp theo, tăng nghiêm ngặt, không chứa 0 hay số frame cuối loại trừ. Ví dụ `[12,48,96]`. `refine` tạo hồ sơ khác, giữ phép đo và ASR, dựng lại bảng ảnh và kế thừa danh sách cách ly. Nếu biên đã đúng có thể làm tiếp trên bản đo ban đầu.

```powershell
& $py -B $tool refine demo-auto demo-final runs/inbox/cuts.json
& $py -B $tool moments demo-final 40 63 --slow 3 --box 0 0 320 240
$study = Join-Path $repo 'runs/reference/demo-final'
Copy-Item -LiteralPath "$study/review-template.json" -Destination runs/inbox/notes.json
```

`moments` dùng frame gốc, `--box x y w h` là pixel theo nguồn. Tối đa 12 giây nguồn, chậm 1–8 lần. Clip câm giữ đúng số frame, kèm tờ ảnh và số frame gốc. Xác nhận thời gian và khung nhìn bằng hình thật. Tạo bản sao mẫu duyệt sau lần chỉnh cuối. Không thêm, sửa hoặc lưu tệp tùy ý trong thư mục đã niêm phong.

Điền `notes.json` theo [skill](skills/reference-study/SKILL.md). Giữ băm `breakdown`. Ghi đủ tên các tờ ảnh đã xem theo `boards` và các `moments[].sheet`, các mốc đã nghe và giả thuyết kỹ thuật cho mỗi cảnh. `beats[].shots` dùng **ID cảnh từ 1, gồm cả hai đầu**. Các nhịp phải bao phủ liên tục và không trùng. Có thể thêm `headline`, `finding`, `limits`, `cover` là ID cảnh, `beats[].label` và `beats[].show` tối đa ba ID trong nhịp. Mỗi quy luật cần quan sát, cách áp dụng và phép kiểm cụ thể. Ghi rõ khi không có một yếu tố.

Viết `plan` cho câu chuyện độc lập. Mỗi pha có mục tiêu, các shot có hành động, engine, dàn cảnh, tiếng, thời lượng, lời, khoảng nghỉ và thời gian đọc hoặc đọng. Tính số tiếng tối đa trong mỗi shot bằng `floor((seconds − pause) × pace)`. Ví dụ 2,5 giây có 1 giây nghỉ và tốc độ 4 tiếng/giây chứa tối đa 6 tiếng. Khoảng đọng sau câu đùa nằm trong phần không lời, thời gian đọc có thể trùng lời. Đặt `readHold` hoặc `jokeHold` bằng 0 khi không áp dụng. Dùng mức dương riêng cho `readMin` và `jokeMin`, không xem giá trị mẫu là tiêu chuẩn cho mọi thể loại. Viết số, tên và từ viết tắt theo cách đọc. Với VieNeu dự toán 3,8–4,5 tiếng/giây, luôn đo lại take.

```powershell
& $py -B $tool review demo-final runs/inbox/notes.json
& $py -B $tool verify demo-final
```

Bản đo thô giữ trạng thái `VISION_REQUIRED` để cố định căn cứ duyệt. Sau duyệt, `VIDEO.md` ghi người đọc `agent`, `review.json` lưu nhận xét, `report.html` hiển thị Breakdown, Playbook và Remake Plan. `blueprint.json` chỉ chứa chỉ dẫn, kế hoạch, mã nghiên cứu và các băm cách ly. `verify` báo `review verified` khi hồ sơ đã duyệt còn khớp. Kiểm toàn vẹn không chứng minh ai đã xem, chất lượng đúc kết hay dự đoán thị hiếu. Nếu cần sửa bản đã duyệt, dùng ID mới, đo hoặc `refine` rồi duyệt lại.

<a id="bind"></a>
## 4. Chuyển sang sản xuất khi có yêu cầu

Agent đọc `principles` và `phases`, đối chiếu brief, tạo storyboard và nguồn riêng. Không dùng lời chép, khung hình, âm thanh hoặc tệp phân tích làm asset. Trong thư mục job mới bên dưới `runs/`, dùng đúng một trong hai tệp kế hoạch hiện có, trước preview.

```powershell
Push-Location runs/v2/my-new-job
& $py -B $tool bind demo-final plan.json
# Nếu quy trình chỉ có settings.json, dùng tên đó thay plan.json
Pop-Location
```

Trong Python dùng `config = reference.bind(config, 'demo-final')` trước các bước `hyperframes.bind`, `montage.bind` hoặc `sound.score`. Giữ trường `reference` trên mọi lần tạo settings, mọi variant và revision. Tệp liên kết chỉ mang ID, băm blueprint và danh sách băm cấm. Không gắn blueprint vào `rights`. Chạy preview, approve, render, qa, review, gate, deliver như thường lệ. Nếu nguồn đã đổi, nghiên cứu lại và tạo revision mới. Giữ thư mục nghiên cứu khi còn làm việc với job đã liên kết.

### Phạm vi cách ly

- `quarantine.json` niêm phong SHA-256 tệp nguồn, lớp âm, bản chép, ảnh, video, dữ liệu và lịch sử. Gói mới kiểm khai báo, băm cha, byte thực, tài sản, master, công cụ và cả bản sao đã đóng gói trước khi chuyển vào `jobs/`. Kiểm cả thư viện đang có tại máy ngay cả khi chưa bind. Liên kết thiếu hoặc sai so với bản đã duyệt làm mất hiệu lực phê duyệt. Không được bỏ liên kết để né kiểm tra.
- Dấu hiệu hình và tiếng chỉ nằm trong `runs/reference/`. Đối chiếu bổ sung tìm các khung có chi tiết tương tự sau đổi kích thước hoặc đổi mã và các cửa sổ phổ 400 ms có đủ biến thiên. Có kiểm thêm bản sao nhúng base64 và thành viên ZIP trực tiếp. Khi bị chặn, xem lại nguồn và thay bằng tài sản độc lập. Gói phục hồi tách khỏi workspace chỉ mang danh sách băm, không chứa mẫu hay dữ liệu đối sánh.
- SHA-256 chặn chắc bản sao có cùng byte. Đối sánh nội dung không bảo đảm nhận ra mọi crop, lớp phủ, đoạn rất ngắn, tiếng đã trộn, biến đổi hình học hoặc bản phái sinh. Có thể nhận nhầm nội dung gần giống. Kiểm cả chuỗi nguồn và master bằng mắt, tai. Không tuyên bố hệ thống kiểm duyệt bản quyền hoặc tự bảo đảm tính nguyên bản.
- Bộ kiểm không chấp nhận mốc cắt co giãn tỷ lệ máy móc với cùng số cảnh từ bốn trở lên, tham chiếu tệp media trong kế hoạch và một số trường hợp trùng lời. Kiểm thủ công cả bố cục, ngôn từ và ý tưởng. Không coi qua kiểm số là qua duyệt nghệ thuật.

## 5. Kiểm chứng và nguồn kỹ thuật

Chạy từ gốc project. Các fixture tự sinh tại `runs/v2/`, không cần mạng, tải model hay ghi vào job cũ.

```powershell
& $py -B -m unittest discover -s v2 -p test_reference.py -v
& $py -B -m unittest discover -s v2 -p 'test*.py' -v
```

Tham khảo cách phân lớp và nghiên cứu theo cảnh của [rea-video tại revision đã khảo sát](https://github.com/JuneYaooo/rea-video/tree/80deb2b46c09242aa3bf20fcd2ba65beb84c0345) và [định dạng VIDEO.md](https://github.com/videomd/videomd). Công cụ chạy độc lập, dùng OpenCV và FFmpeg sẵn có, không phụ thuộc pipeline remake của upstream. Silero qua [sherpa-onnx](https://k2-fsa.github.io/sherpa/onnx/vad/silero-vad.html) chỉ cần cho clip có âm. Khả năng nhận dạng tiếng Việt dùng lại [voice_asr.py](voice_asr.py).
