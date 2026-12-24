# Từ master đã duyệt đến gói chuẩn bị đăng

Chạy [publish_pack.py](publish_pack.py) **sau** `studio.py gate` và `deliver` khi cần Shorts, Reels, ảnh bìa hoặc nội dung đăng. Công cụ chạy tại máy, đọc một biến thể đã bàn giao và tạo thư mục mới. Dừng ở bản nháp nội bộ. Không gọi dịch vụ, OAuth, API nền tảng hoặc tạo lịch đăng.

## Chạy từ gốc dự án

Dùng Python 3.11 của [workspace](../AGENTS.md) có NumPy, SciPy, OpenCV và Pillow. Cần `ffmpeg`, `ffprobe` trên PATH, bộ mã hóa libx264, AAC, libmp3lame và bộ lọc loudnorm. Dùng Be Vietnam Pro ExtraBold đã có trong `runs/hyperframes/0.10.63/vendor/`, kiểm SHA-256 theo [khóa font](hyperframes-lock.json). Nếu thiếu font này thì dùng Arial Bold có sẵn trên Windows. Font có sẵn nhưng sai hash sẽ chặn. Chế độ `kinetic` cần thêm bộ lọc `ass` của FFmpeg có libass. Kiểm bằng `ffmpeg -hide_banner -h filter=ass`. Không tải font khi chạy. Không cần khởi động trình duyệt, cài TTS hay thiết lập tài khoản.

Agent chọn đúng thư mục chứa `manifest.json` của biến thể, chuẩn bị kế hoạch trong `runs/` và chọn đích chưa tồn tại ở ngoài gói. Ví dụ dưới dùng bản R2 đã kiểm lại và một tên xuất mới để chạy lại ở máy có đủ dữ liệu. Thay các đường dẫn theo job thực tế.

```powershell
$py = (Get-Command python).Source
$lab = 'runs/v2/publish-pack-e2e'
$source = "$lab/runner/jobs/qualified/revisions/r2/variants/main"
& $py -B v2/publish_pack.py $source --plan "$lab/plan.json" --out "$lab/replay/publish-pack"
if ($LASTEXITCODE -ne 0) { throw 'Không có gói mới được duyệt để đối chiếu.' }
```

Có thể truyền đường dẫn `manifest.json` thay thư mục. Nếu đã nhận mã băm từ biên bản bàn giao, thêm `--manifest-sha256` với đúng 64 ký tự hex chữ thường. Lấy mã từ biên bản đáng tin cậy để kiểm độc lập. Việc băm lại một tệp vừa nhận chỉ cho biết trạng thái hiện tại.

- Kiểm `DELIVERED`, phạm vi nội bộ, master, Technical QA và Artistic QA trước khi dựng. Dùng mã hiện hành của project để kiểm toàn bộ danh mục, cách ly mẫu tham khảo và chạy Gate lại, gồm giải mã và so bằng chứng. Gate có thể lâu hơn phần cắt clip.
- Từ chối bản đang giao dở, sai định danh, lệch hash, công cụ cũ hoặc thiếu xác nhận. Khi giao lại job cũ, giữ nguyên nguồn và tạo vùng làm việc khác để duyệt lại theo [restore.md](restore.md). Không đổi hash hay sao chép quyết định để lách kiểm tra.
- Ghi vào thư mục tạm và kiểm lại danh mục nguồn trước khi chuyển toàn bộ sang đích. Đích mặc định là `runs/v2/publish-pack/`. Không ghi vào `v2/jobs/`, vùng tham khảo hoặc bên trong gói đã bàn giao.
- Chỉ chạy trên gói nội bộ tin cậy. Hash kiểm toàn vẹn nội dung. Không có chữ ký số để xác minh danh tính người duyệt. Không chạy nhiều lệnh `build` trong các luồng cùng tiến trình vì Gate dùng thư mục làm việc của tiến trình.

## Kế hoạch do agent lập

Không bắt người dùng viết JSON. Bỏ `--plan` để lấy toàn bộ master ngang có âm thanh, nền mờ 720×1280, hai tiêu đề từ tiêu đề storyboard và lời thoại, ảnh bìa đề cử từ giữa các cảnh. Nếu thiếu câu tiếng Việt đủ nghĩa, chủ đề khác giữa bản dài và ngắn, hoặc tiêu đề quá dài cho bìa, agent cần biên tập kế hoạch. Không tự dịch tên riêng hay suy đoán tình tiết.

Ví dụ cắt riêng phần câu đố của phim dưới biển. Hai cặp tiêu đề và mô tả cho bản ngắn dùng đúng hình có trong đoạn trích. `copy` của bản ngang có thể để công cụ trích từ lời gốc.

```json
{
  "masterSha256": "cdb3fa0222aeefb73a687eee9a1b494b951c33fb8798a3fd65d9754826263dcd",
  "highlights": [
    {"start":"5.6056","end":"16.1161","mode":"blur","width":720,"headline":"ĐÁ HAY CÁ?"}
  ],
  "covers": [
    {"title":"ĐÁ\nHAY CÁ?","kicker":"DƯỚI ĐÁY BIỂN","frame":482,"focusX":0.65},
    {"title":"MẮT\nCỦA AI?","kicker":"BÍ MẬT DƯỚI BIỂN","frame":246,"focusX":0.415,"zoom":1.38}
  ],
  "shortCopy": [
    {"title":"Đá hay cá?","description":"Thử tìm con vật trên mỏm đá trước khi máy quay đến gần."},
    {"title":"Chỉ một con mắt làm lộ cả con cá","description":"Bạn nhìn thấy đốm xanh ở giây thứ mấy?"}
  ],
  "hashtags":["Đáy biển","Cá cần câu","Sinh vật biển"],
  "chapterTitles":{"s3":"Đố bạn tìm ra","s4":"Chấm xanh trên mỏm đá"}
}
```

| Trường | Cách dùng |
|---|---|
| `masterSha256` | Nên ghi để kế hoạch không áp nhầm sang revision khác. Mọi mốc tính từ đầu master. |
| `highlights` | Mỗi mục xuất một video riêng. Thời gian bằng giây thập phân hoặc phân số. Đầu lấy, cuối loại. Có thể dùng `[]` để chỉ xuất gói ngang và ảnh bìa. |
| `mode` | `blur` giữ nguyên toàn cảnh trên nền mờ. `headline` tùy chọn nằm ở lề trên. `{"start":"1.5","end":"9","mode":"crop","focusX":0.35,"width":1080}` phóng đầy khung theo điểm ngang 35% trên nguồn, giới hạn ở hai mép. Tiêu điểm cố định suốt đoạn. |
| `captionMode` | `phrase` mặc định giữ phụ đề theo cụm. `kinetic` tô một tiếng đang đọc trong cụm ngắn và xuất thêm ASS. Có thể đặt ở cấp kế hoạch hoặc từng đoạn. |
| `width` | 720 hoặc 1080. Chiều cao tương ứng 1280 hoặc 1920. Dùng bản 16:9 có AAC 48 kHz, không có phụ đề đã gắn cứng. Với phim đã gắn phụ đề cần một master sạch được duyệt riêng. |
| `covers` | 2–3 thiết kế, mỗi thiết kế xuất cả PNG 1280×720 và 720×1280. `frame` đếm từ 0. `focusX` từ 0 đến 1, `zoom` từ 1 đến 3. Dùng `\n` để gợi ý ngắt dòng, `kicker` là nhãn ngắn tùy chọn. Bỏ `frame` để xếp hạng ứng viên theo chi tiết và tương phản. Kiểm lại bằng mắt trước khi chọn. Ảnh bìa chỉ lấy khung từ master đã qua Gate. |
| `copy` và `shortCopy` | Mỗi danh sách gồm 2 hoặc 3 cặp `title` và `description`. Tiêu đề tối đa 100 ký tự, không trùng. Nếu bỏ `shortCopy`, các kênh dọc dùng chung `copy`. Khi nhiều đoạn khác chủ đề, chạy kế hoạch riêng cho từng nhóm để tránh mô tả lệch cảnh. |
| `chapterTitles` | Đổi nhãn theo ID shot của track chính. Vị trí lấy từ `timeline.json`, đối chiếu các đoạn cắt và hòa hình theo `edl.json` của Montage. Vẫn lưu số khung chính xác nếu mốc hiển thị đã làm tròn đến mili giây. |
| `hashtags` | Dùng cụm tiếng Việt có dấu. Xuất cả NFC và bộ không dấu, ví dụ `#NămNhuận` và `#NamNhuan`, `#ĐáyBiển` và `#DayBien`. Không cắt mất nguyên âm. |

## Phụ đề dọc tô từng từ

Giữ `phrase` khi người xem cần đọc nguyên câu, khi hai người nói chồng nhau hoặc không có stem lời riêng. Chọn `kinetic` cho đoạn có một lời dẫn rõ và cần dẫn mắt theo từ khóa. Cả hai chế độ đều giữ nguyên tiếng và FPS của đoạn trích. Tùy chọn CLI ưu tiên hơn cấu hình của từng đoạn, sau đó mới dùng cấu hình chung. Bỏ mọi tùy chọn mới giữ nguyên cách xuất và tên tệp cũ.

```powershell
& $py -B v2/publish_pack.py $source --plan "$lab/plan.json" --caption-mode kinetic --out "$lab/kinetic-replay/publish-pack"
if ($LASTEXITCODE -ne 0) { throw 'Kiểm tra log, stem lời, font và bộ lọc ass.' }
```

Muốn xuất hai chế độ cùng lượt, đặt trong kế hoạch và bỏ `--caption-mode` trên dòng lệnh.

```json
{
  "captionMode": "phrase",
  "highlights": [
    {"start":"5.6056","end":"16.1161","mode":"blur"},
    {"start":"5.6056","end":"16.1161","mode":"blur","captionMode":"kinetic"}
  ]
}
```

| Đầu ra khi đoạn đầu dùng `kinetic` | Cách kiểm |
|---|---|
| `shorts/short-01-kinetic.mp4` | Hình đã gắn chữ bằng chính tệp ASS. Màu vàng là từ đang đọc. Các từ khác màu trắng trên nền đậm. |
| `previews/short-01-kinetic-vscode.mp4` | Cùng luồng hình với bản AAC, âm thanh MP3 stereo 48 kHz. Mở và nghe ở tốc độ thường. |
| `shorts/short-01-kinetic.vi.ass` | UTF-8, một sự kiện `active` cho mỗi tiếng, đặt lại màu sau tiếng đó. Dùng trên hình sạch khi cần biên tập. Cài cùng font nếu đọc ASS trên máy khác. |
| `shorts/short-01-kinetic.vi.srt` | Phụ đề văn bản theo cụm, không có lệnh đổi màu. Không bật chồng lên bản gắn chữ. |
| `publish.json` | `shorts[].captions[].words[]` ghi `text`, `samples` ở 48 kHz, `cs` theo đơn vị 10 ms của ASS và `frames` trên bản dọc. Các cặp đều lấy đầu, loại cuối, gốc 0 là đầu đoạn trích. `cue` liên kết với `timeline.json`. |

**Cách căn.** [Bộ căn từ](publish_kinetic.py) dùng lời và mốc mẫu đã qua Gate trong `timeline.json`. Với SRT rời, Gate đối chiếu SRT với các cue này. Giữ `captionParts` đã duyệt và đo trên `speech.wav` ở 48 kHz. Lọc khoảng lặng hai đầu, đo năng lượng mỗi 5 ms và dùng khoảng nghỉ, độ giảm năng lượng, phụ âm, dấu câu và ước lượng số tiếng để tìm chuỗi mốc tăng dần. Căn toàn câu trước khi lấy phần giao với highlight. Không dùng độ dài cảnh, nhạc nền hay số ký tự để kéo chữ cho đầy video.

- Giữ biên cue, phân đoạn phụ đề và dấu kết câu. Mỗi cụm 3–5 tiếng tách bằng khoảng trắng. Câu ngắn hoặc phần còn lại sau cắt có thể chỉ 1–2 tiếng. Không mượn tiếng của câu kế tiếp. Nếu cắt trúng từ, xem `clipped` và nghe lại.
- Trong nhịp nghỉ ngắn giữa hai tiếng trong cụm, có thể giữ chữ trắng, tắt tô màu. Với khoảng nghỉ từ 180 ms theo mốc ASS, ẩn cả cụm. Trên lời liền, hai tiếng dùng chung mốc chuyển màu. Biên kết thoại được làm tròn vào trong đến khung trọn vẹn và mốc ASS 10 ms để không tràn qua nhạc đuôi. Khi gắn chữ, bộ lọc ASS đọc đúng mili giây của khung theo FPS hữu tỉ, sau đó khôi phục mốc hình gốc. Cách này tránh giữ thừa một khung do sai số số thực ở các mốc như 7,65 giây tại 60 fps.
- Đây là mốc ước lượng theo âm học. Nối âm nhanh, tên riêng, số, viết tắt, phụ đề dịch và cách đọc khác chữ hiển thị có thể lệch. Kiểm từng lần đổi màu trên hình đã giải mã và nghe trực tiếp. Không suy ra căn chính xác âm vị từ số khung. Không dùng kết quả ASR để tự thay lời.
- Từ chối `kinetic` khi thiếu stem đã duyệt, lời chồng, cue câm, chữ không vừa, lệnh định dạng chèn vào văn bản hoặc thời lượng từ không đủ để hiện một khung. Phần từ bị cắt chỉ còn dưới một khung có thể bị bỏ. Chọn lại biên, duyệt lại nguồn hoặc chọn `phrase` tường minh. Không tự đổi chế độ.

## Kiểm tra gói trước khi giao

1. Đối chiếu `main/master.mp4` với hash đầu vào. `main/vi.srt` đi kèm khi nguồn có phụ đề. `publish.md` nhóm theo kênh, có đường dẫn tương đối, nguồn và danh sách cần xác nhận. `publish.json` ghi ID nguồn, hash, lựa chọn cho YouTube ngang, YouTube Shorts, TikTok, Reels và Facebook. Các URL HTTPS dẫn nguồn chỉ dùng để trích dẫn. Mã tài sản thuộc manifest gốc, không phải tệp cần mang theo.
2. Xem từng `shorts/short-NN.mp4` và nghe `previews/short-NN-vscode.mp4` ở tốc độ thường. Bản dọc dùng H.264 4:2:0 và AAC 48 kHz cùng số kênh với master. So LUFS, dBTP theo giới hạn của job, sai lệch âm thanh tối đa 2 ms hoặc chặt hơn theo brief, tương quan từng kênh có tiếng trên 0,95. Bản nghe sao chép hình và dùng MP3 stereo 48 kHz. Đo lại sau mã hóa. Nếu đoạn quá ngắn, im lặng hoặc không thể đạt mức âm bằng thay đổi gain tuyến tính, chọn lại điểm cắt.
3. So `span.requested` với `span.frames` và `span.samples`. Quy đổi hai biên độc lập sang khung gần nhất bằng FPS hữu tỉ, sau đó lấy mốc mẫu tuyệt đối. Nếu master kết thúc giữa khung, chỉ bù phần im lặng còn thiếu ở đuôi hình. Phụ đề dùng cue và `captionParts` gốc, bỏ khoảng lặng ở hai đầu theo `speech.wav` nếu có. Khi thiếu stem lời, chỉ có bằng chứng từ timeline. Xem `captionTiming`.
4. Với `phrase`, so SRT dọc với chữ trên hình. Chỉ lấy phần giao với đoạn cắt, đặt lại mốc 0, làm tròn vào trong theo mili giây và theo khung trọn vẹn. Phụ đề hai dòng ưu tiên ngắt ở dấu câu hoặc đầu cụm từ khi vừa chiều ngang. Giữ ngắt dòng giữa hai người nói. Không kéo chữ qua phần nhạc đuôi. Phần ngắn hơn một khung trọn vẹn được bỏ. Câu cắt ngang mang `clipped: true` và vẫn giữ văn bản của cụm. Chọn lại biên nếu mất ý hoặc hụt tiếng. Không có canh từng từ hoặc nhận dạng lại. Tránh bật thêm SRT nếu bản dọc đã có chữ.
   Với `kinetic`, so mốc `active` trong ASS, chữ tô trên hình và từng tiếng trong stem lời. Đặc biệt kiểm khoảng ngắt giữa hai câu cùng cue, đầu cuối đoạn và phần nhạc sau lời cuối.
5. Xem cả `covers/thumbnail-NN.png` và `covers/cover-NN.png` ở cỡ điện thoại. Công cụ đo vùng chữ gồm dấu, giữ lề 5%, giảm cỡ hoặc từ chối khi tràn. Tỷ lệ tương phản tối thiểu 4,5 trên nền dưới từng dòng. Tự kiểm ngữ nghĩa, chủ thể, chữ cũ, giao diện che khuất và chính tả. Bản dọc và bìa có trạng thái `derivativeReview: REQUIRED` ngay cả khi master PASS.
6. Đối chiếu `rights.credits` và `rights.unknown` với `asset-manifest.json`. Kiểm phạm vi sử dụng của hình, nhạc, lời, chữ, quyền cắt trích và dòng ghi công. `publication: NOT_ASSESSED` hoặc `license: UNKNOWN` đều giữ `HOLD_BEFORE_PUBLIC_UPLOAD`. Nếu đường dẫn nguồn riêng tư đã lược bỏ, tra lại theo ID và SHA-256 trong hồ sơ nội bộ. Không đưa tài liệu nội bộ, tài nguyên tham khảo hay thông tin tài khoản lên nền tảng.

## Tái kiểm

Từ gốc chạy `python -B -m unittest discover -s v2 -p test_publish_pack.py -v` rồi `python -B -m unittest discover -s v2 -v`. Các kiểm thử dùng thư mục tạm, kể cả khi đi qua `studio.py deliver`. Mốc đối chiếu thiết kế nằm trong [khảo sát repo số 5](../survey/10/audit.md). Phần tích hợp dùng lại Gate, quy ước cue, Montage và bản nghe của V0.2.1. Không nhập script, giọng mẫu hay cơ chế đăng của repo khảo sát.
