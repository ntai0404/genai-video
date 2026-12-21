# genai-video · V0.2.1

[Sản phẩm làm được gì?](PRODUCT_CAPABILITY_MAP.md) Xem các loại video, ví dụ đã kiểm chứng, giới hạn chất lượng và thời gian thực hiện.

**Đang vận hành theo yêu cầu.** Xem [checklist và nghiệm thu](v2/FIX-0.2.1.md). Với đối tượng có thật, kiểm danh tính, nguồn gốc và vị trí sử dụng trên master. Bản thử nội bộ ghi giấy phép chưa rõ là UNKNOWN và vẫn được dựng. Công bố và phân phối cần quyết định riêng. Không tự tạo bản thay thế. Xem [quy trình và hợp đồng nguồn](v2/README.md#sources).

Mở thư mục này trong agent có thể đọc tệp, chạy công cụ local, xem ảnh và nghe âm thanh khi cần. Mô tả video bằng lời. Agent chịu trách nhiệm sáng tác, dựng, kiểm tra và bàn giao. Không cần người dùng viết JSON. Không có lệnh một bước biến văn bản thành phim.

> Ví dụ yêu cầu — Làm video dọc 12 giây hướng dẫn gấp áo, có lời dẫn tiếng Việt và phụ đề. Ưu tiên nhìn rõ từng thao tác, không dùng nhạc.

Agent đọc [AGENTS.md](AGENTS.md) trước. Dùng đúng phiên bản theo trạng thái nghiệm thu. [V0.1](#v01) dành cho luồng GiveMotion cũ. Phiên bản trong package.json và lệnh npm thuộc V0.1. Không cần Kiro, tài khoản AI bổ sung hoặc dịch vụ điều phối để sản xuất.

| Cần làm | Điểm vào |
|---|---|
| Sản xuất, sửa video, tiếp quản job | [Hướng dẫn agent](AGENTS.md) · [8 skill](v2/skills/) · [Công cụ local](v2/README.md) |
| Xem bản giao có lời Việt và phụ đề | [Miếng vá trên trăng](v2/jobs/moon/revisions/r2/variants/main/master.mp4) · [Bộ nguồn](v2/jobs/moon/revisions/r2/variants/main/) |
| Xem bản dọc im lặng | [Khe hẹp](v2/jobs/gap/revisions/r1/variants/main/master.mp4) · [Bộ nguồn](v2/jobs/gap/revisions/r1/variants/main/) |
| Xem cách đổi engine, tỉ lệ, nhạc | [Hai biến thể thủy điện](v2/jobs/hydro/revisions/r2/variants/) · [Cá đèn lồng R2](v2/jobs/reef/revisions/r2/variants/main/) |
| Kiểm tra kết quả đã nghiệm thu | [Báo cáo](v2/ACCEPTANCE.md) · [Checklist 17 task](.kiro/specs/genai-video-v0-2/tasks.md) · [Thiết kế](.kiro/specs/genai-video-v0-2/design.md) |

## Tiếp quản không dựng phim

Từ gốc repo, PowerShell trên Windows. Trước hết thử môi trường hiện có. Dùng UTF-8, Python 3.11 và `-B` để tránh tạo cache trong gói đã băm.

```powershell
git status -sb
$env:PYTHONUTF8 = '1'
$py = (Get-Command python.exe).Source
& $py -B v2/contracts.py v2/example
& $py -B v2/test_contracts.py -v
& $py -B -c "import sys, PIL, cv2, numpy, scipy; print(sys.version, PIL.__version__, cv2.__version__, numpy.__version__, scipy.__version__)"
ffmpeg -version
ffprobe -version
```

Kỳ vọng ví dụ hợp đồng có 24 frame, ba test đạt. Hợp đồng chỉ cần thư viện chuẩn. Nếu thiếu thư viện media, tạo môi trường riêng ở đường dẫn mới dưới `runs/`. Không ghi đè môi trường đã dùng. Các phiên bản sau là cấu hình đã thử cho đường Python.

```powershell
python -m venv runs/video-env
$py = (Resolve-Path runs/video-env/Scripts/python.exe).Path
& $py -m pip install --only-binary=:all: numpy==1.26.4 Pillow==12.2.0 opencv-python==4.6.0.66 scipy==1.15.3
```

Kiểm một gói đã có. Không tạo `preview`, `render` hoặc `qa` trong gói. Tên tệp, hash và cả tệp thừa ảnh hưởng kiểm kê.

```powershell
$pkg = (Resolve-Path v2/jobs/moon/revisions/r2/variants/main).Path
Push-Location $pkg
try {
    & $py -B tools/studio.py verify
    if ($LASTEXITCODE -ne 0) { throw 'Gói không toàn vẹn' }
    Get-FileHash master.mp4 -Algorithm SHA256
    ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,sample_rate -of json master.mp4
} finally { Pop-Location }
```

Hai SHA-256 phải khớp, bỏ qua hoa thường. Bản này có H.264 1280×720, 24 fps và AAC 48 kHz. `verify` kiểm manifest và tài sản. Công cụ lịch sử chỉ xác nhận trạng thái cũ. Với V0.2.1, gọi `studio.py gate` từ mã hiện hành cho job schema 2. Gói schema 1 không được duyệt lại bằng thủ tục cũ. Đọc thêm `technical.json`, `artistic.md` và đối chiếu master khi cần duyệt. Kiểm tương tự với `v2/jobs/gap/revisions/r1/variants/main` cho phim dọc.

**Lịch sử.** `python -B v2/acceptance_check.py` cần commit `47c8638`. Lệnh phục hồi kiểu xuống dòng của mốc Windows để đối chiếu pin SHA-256 gốc. Kiểm gói lịch sử riêng, không chuyển duyệt sang schema 2.

## Phụ thuộc theo yêu cầu

- Đường [studio.py](v2/studio.py) dùng Python, NumPy, Pillow, OpenCV và FFmpeg/ffprobe trên PATH. Đã chạy với FFmpeg 8.0.1 có libx264, AAC và loudnorm. SciPy dùng cho âm thanh. Profile local này xuất MP4 H.264 4:2:0 kích thước chẵn. Có thể soạn shot bằng công cụ khác rồi ghép qua nguồn đã kiểm. Không tự đổi định dạng người dùng yêu cầu.
- Tiếng Việt có thể dùng bản thu đã xác minh hoặc giọng mới theo brief. Đường Piper tùy chọn cần onnxruntime 1.23.2, Piper 1.9.2 và cặp model VAIS theo [hướng dẫn giọng](studies/01/voice/README.md). Khi dùng venv, cài onnxruntime bằng `& $py -m pip install onnxruntime==1.23.2`, dùng chính `$py` cho lệnh pip cài Piper vào `runs/vo/libs`. Chỉ làm các bước lấy phụ thuộc còn thiếu, bỏ lệnh tạo mẫu khảo sát. Model trong `runs/vo` không theo Git. Nghe lại từng câu. Các WAV trong gói đủ để phát lại mà không tải model. [sound.py](v2/sound.py) mặc định dùng Arial Bold của Windows khi gắn chữ. SRT rời không cần font này.
- Khả năng AI, quyền dùng tài sản và quota phụ thuộc phiên. Thử đúng chức năng cần dùng. Không đưa nội dung riêng tư ra ngoài, không phát sinh phí ngoài hoặc tự công bố. Gói mẫu dùng để đánh giá nội bộ. Chưa xác nhận quyền thương mại.
- `python -B v2/regress.py ../runs/v021-baseline.txt` xuất baseline V0.1 vào thư mục sạch. So mã ngoài V0.2, trừ hai tài liệu bàn giao README và AGENTS. Cần thư mục runs/ và khả năng cài dependency npm. Xem [kết quả nghiệm thu](v2/FIX-0.2.1.md).

## Chọn cách dựng theo yêu cầu

Đọc [hướng dẫn chọn phương pháp](v2/README.md#method) và [bằng chứng vận hành](v2/PRODUCTION-CHECK.md). Chỉ dùng công đoạn phục vụ đầu ra. Có thể nhập bản dựng hình từ phần mềm bất kỳ, dùng cảnh do agent soạn hoặc kết hợp cả hai trước khi ghép. Đo lại nguồn thật và âm thanh trên master. Không cần cài công cụ anime, GPU, TTS hay font phụ đề cho mọi job.

Lời Việt mới mặc định dùng [VieNeu v3 Turbo local, 48 kHz](v2/VieNeu.md) khi có môi trường. Tra [25 giọng theo nội dung](studies/voice-casting/README.md), giữ tốc độ gốc và nghe từng take. Trên máy đã thử, mở `runs/local-acting/listen-turbo-387/index.html` để so giọng. Piper là dự phòng cho brief phù hợp một giọng. Bản thu gốc bắt buộc phải giữ nguyên.

## Giới hạn vận hành

Đã kiểm chứng sản xuất có agent, với QA hình theo mốc và nghe bản cuối có tiếng. Không suy từ nhãn PASS ra khả năng tự động xem nghe. Giọng và nhạc tổng hợp có thể còn máy móc. Kiểm khép miệng theo năng lượng giọng chưa đạt mức âm vị. Sinh video native, animation 3D, lip-sync âm vị và chuyển động chân thực nâng cao chưa được nghiệm thu. Chưa chứng minh chuyển máy hoặc nhà cung cấp bất kỳ. Dừng khi thiếu điều kiện bắt buộc. Chỉ phát triển khi có nhu cầu hoặc sự cố thực tế.

<a id="v01"></a>

## V0.1 · GiveMotion

### Video thử nghiệm

[![Ba giai đoạn nhật thực toàn phần](artifacts/v0.1/runs/eclipse/revision-R6z9Hp/final.png)](artifacts/v0.1/runs/final/revision-tjswlx/output.mp4)

| Lần chạy | MP4 | Kiểm tra |
|---|---|---|
| Nhật thực · 18 giây | [Bản sau chỉnh sửa](artifacts/v0.1/runs/eclipse/revision-R6z9Hp/output.mp4) · [Bản chạy lại](artifacts/v0.1/runs/final/revision-tjswlx/output.mp4) | [Ảnh trước khi sửa](artifacts/v0.1/runs/eclipse/revision-k0Uk9x/snapshot/sheet.png) · [Ảnh sau khi sửa](artifacts/v0.1/runs/final/revision-tjswlx/snapshot/sheet.png) · [Thông số](artifacts/v0.1/runs/final/revision-tjswlx/verify.json) |
| So sánh engine · 24 giây | [GiveMotion](artifacts/v0.1/poc/gm/out/gm-poc.mp4) · [HyperFrames](artifacts/v0.1/poc/hf/poc-video/out/hf-poc.mp4) | [Kết quả PoC](poc-report.md) |
| Kiểm tra tính lặp lại · 24 giây | [Lần A](artifacts/v0.1/runs/poc-repeat-y3j56b/A/output.mp4) · [Lần B](artifacts/v0.1/runs/poc-repeat-y3j56b/B/output.mp4) | [Kịch bản kiểm thử](test/repeat.mjs) |

[Thư mục bản thử nghiệm](artifacts/v0.1/) lưu cả bản nháp và kết quả QA. Các đường dẫn trong state.json và snapshot.json tính từ thư mục này. Mã kiểm chứng trong nhật ký thuộc lần chạy gốc. Tạo job mới để chạy lại.

Một coding agent đọc prompt, viết nội dung và chuyển động, xem ảnh rồi sửa từng cảnh. CLI local tạo các tệp, chạy GiveMotion 0.1.9, kiểm soát lượt sửa và đo video bằng ffprobe. Kết quả là MP4 H.264 không âm thanh, 1920×1080, 30 fps, dài 15–30 giây.

### Chạy từ prompt

Mở project trong coding agent có khả năng xem ảnh và yêu cầu tạo video, ví dụ “Tạo video 18 giây giải thích ba giai đoạn nhật thực toàn phần bằng tiếng Việt.” Agent thực hiện [quy trình V0.1](AGENTS.md#v01). Lệnh `start` chỉ ghi nhận prompt. Không có model tự chạy trong terminal. Để tích hợp vào agent có sẵn, truyền hai hàm `draft` và `inspect` theo interface `Author` rồi gọi `new PipelineController(agent).execute(prompt, outputDir)`.

### Thiết lập local

Cần Node.js 20+, FFmpeg, ffprobe và Chrome được GiveMotion nhận diện. Chạy tại thư mục có package.json.

~~~powershell
npm.cmd ci
npm.cmd run build
npx.cmd givemotion doctor
ffprobe -version
~~~

### Tái hiện ví dụ nhật thực

Ví dụ có sẵn phần sáng tác trong [examples/eclipse.mjs](examples/eclipse.mjs). Với prompt khác, agent soạn nội dung mới. Mỗi lần chạy dùng thư mục job mới để bảo toàn các lần trước.

~~~powershell
$job = 'runs/demo-' + [guid]::NewGuid().ToString('N')
node dist/src/cli.js start $job 'Tạo video 18 giây giải thích ba giai đoạn nhật thực toàn phần bằng tiếng Việt.'
node examples/eclipse.mjs "$job/draft.json"
node dist/src/cli.js preview $job
~~~

Xem `sheet`, các PNG theo thời gian và `check.json` trong thư mục `dir` vừa trả về. Agent ghi đánh giá thực vào `$job/evidence.json` theo [kiểu Review](src/review-qa.ts). Dùng `revision` và mốc thời gian từ `frameTimes` của lần chạy này. Mỗi cảnh cần ít nhất một nhận xét có căn cứ. Dừng nếu không thể xem ảnh.

~~~powershell
node dist/src/cli.js review $job "$job/evidence.json"
if ($LASTEXITCODE -eq 0) { node dist/src/cli.js render $job }
~~~

Exit 2 yêu cầu sửa. Xem `state.json`, cập nhật bản nháp và chạy `node dist/src/cli.js edit $job 'Mô tả thay đổi'`. Nếu chỉ thiếu mẫu thời gian, giữ nguyên bản nháp để CLI tự lấy thêm ảnh. Sau đó xem ảnh mới và đánh giá lại. Exit 1 báo lỗi hoặc hết ngân sách. Không tự chạy lại Render.

Thư mục `revision-*` lưu script, storyboard, HTML, kết quả Check, Snapshot và Review. Khi thành công, CLI trả đường dẫn đến `output.mp4` và ghi `verify.json` cùng thư mục. Chỉ giao file khi trạng thái job là `done`. Giữ nguyên vị trí thư mục job trong lúc chạy vì state dùng đường dẫn tuyệt đối. Các tệp trong `runs/` là dữ liệu local và được bỏ qua trong Git.

### Kiểm thử

- `npm.cmd test` build TypeScript và chạy kiểm thử Node, gồm 20 thuộc tính với fast-check. Các tình huống điều phối dùng tiến trình giả lập, gồm cả lỗi và trường hợp thay đổi bằng chứng sau duyệt.
- `npm.cmd run test:render` cần `poc/gm/index.html` và môi trường render thật. Test sao chép composition vào hai thư mục mới, chạy Check và Snapshot, render hai lần rồi so duration, resolution và fps. Không sửa PoC gốc.
- [Danh sách công việc](.kiro/specs/genai-video/tasks.md) liên kết từng đầu việc với yêu cầu.
