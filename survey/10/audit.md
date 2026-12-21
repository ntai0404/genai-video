# 10. YouTube Automation Agent — Thử từng khâu trước khi đăng

**Dùng được một phần.** [Báo cáo Word có ảnh và dạng sóng](YouTube-Automation-Agent.docx) và [bằng chứng định lượng](evidence.json). Đo ngày 21/12/2026. Chưa xác nhận chủ repo từ bài đăng chỉ có tên.

## Chọn đối tượng

[darkzOGx/youtube-automation-agent](https://github.com/darkzOGx/youtube-automation-agent/tree/33900b02ee17389d39e830b4906d90ca61c54fd8) v3.0.0, MIT. Tên gói trùng tên trong ảnh. README có giao diện duyệt, tác nhân sản xuất và quản lý kênh. [Thư mục ví dụ](https://github.com/darkzOGx/youtube-automation-agent/blob/33900b02ee17389d39e830b4906d90ca61c54fd8/examples/README.md) chỉ có hướng dẫn, không dùng làm chứng minh. Ứng viên [strangedeev](https://github.com/strangedeev/youtube-automation-agent/tree/6afd5c81914aede64d579f64998ca082198a7481) cùng tên, giới thiệu Shorts và phim tài liệu dài. Chọn ứng viên đầu để kiểm cả quản lý và dựng. Không suy kết quả sang repo kia.

## Việc giao được, đầu vào, đầu ra và điểm cần duyệt

Các đường dẫn mã dưới đây tính từ [commit cố định](https://github.com/darkzOGx/youtube-automation-agent/tree/33900b02ee17389d39e830b4906d90ca61c54fd8). VERIFIED chỉ xác nhận kết quả quan sát được, kể cả lỗi. Bộ thử gọi mô-đun nguyên bản, thay các hàm đọc ghi DB bằng đối tượng trong RAM. Không khởi động dashboard, OAuth, telemetry, tải lên hoặc lịch đăng.

| Công đoạn và mã | Đầu vào và kết quả thực | Việc còn lại và điều kiện | Bằng chứng |
| --- | --- | --- | --- |
| Chủ đề, agents/content-strategy-agent.js | Nhập chủ đề có sẵn, tạo chiến lược bằng mẫu | Người chọn đề tài. Tìm xu hướng thật dùng YouTube API | VERIFIED mẫu, NOT_TESTED xu hướng |
| Nguồn, utils/source-ingest-service.js | Đưa 193 ký tự, URL và tiêu đề từ [USNO](https://aa.usno.navy.mil/faq/leap_years) vào ingestText, nhận 3 ý và nguồn. Rỗng bị từ chối | Tôi đọc và tóm tắt nguồn. Không kiểm trình tải web tích hợp | VERIFIED |
| Lời, agents/script-writer-agent.js | Thử ban đầu rồi 3 lần kiểm có researchSources, requestedLength, brandVoice và channelConstraints đúng trường. 3/3 mẫu tiếng Anh lẫn Việt, 7 phút 35 giây ước tính, không có 1900 hoặc 2000, còn chỗ trống | Mẫu không đạt. Tôi viết bốn câu. Không chạy AI bên ngoài hoặc máy chủ mô hình riêng | VERIFIED |
| Dữ kiện, utils/provenance-service.js | Claim pending cho blocked. Claim supported thiếu nguồn báo 400. Không khai claim trả not_required. Gắn nhãn verified cho nguồn và supported cho câu cố ý sai về 1900 vẫn được verified | Kiểm liên kết và nhãn, người duyệt chịu trách nhiệm đọc nghĩa và đối chiếu. Câu sai chỉ dùng thử, không đưa vào phim | VERIFIED |
| Hình và dựng, utils/shorts-repurposing-service.js | Không có master trả 409. Tôi làm 4 thẻ ngang 5 giây bằng HTML và FFmpeg. propose chọn đủ 4 cảnh. render xuất MP4 dọc nền mờ | Không tự tìm cảnh ở đường thử. Stock và tạo video qua dịch vụ chưa chạy. Duyệt nguồn còn chờ | VERIFIED bản dọc, NOT_TESTED tạo hình tự động |
| Giọng, utils/ai-video-generator.js | Gọi generatePiperTTS 4 lần với số viết bằng chữ. WAV 22.050 Hz. Tôi canh câu theo 0, 5, 10, 15 giây và ghép vào master bằng FFmpeg | Duyệt phát âm, nhịp và ngắt câu. Không gọi đường giả lập TTS. [Hồ sơ giọng](https://huggingface.co/rhasspy/piper-voices/tree/main/vi/vi_VN/vais1000/medium) | VERIFIED |
| Phụ đề, utils/kinetic-captions-service.js | SRT và ASS kèm phụ đề tô từ trên MP4. 2/12 cụm vắt qua biên câu. Câu cuối còn chữ sau khi tiếng kết thúc 3,10 giây | Căn lại theo bản thu. Mã chia theo từ và thời lượng cảnh, không đo âm vị | VERIFIED |
| Ảnh, agents/thumbnail-designer-agent.js | Tiêu đề thành JPEG 1280 × 720. R1 42.897 byte, R2 38.702 byte, cùng chữ MUST WATCH | Kiểm ngôn ngữ và ý nghĩa. Ảnh R2 bỏ số 2000 | VERIFIED |
| Tiêu đề, mô tả, agents/seo-optimizer-agent.js | Tạo 22 thẻ mỗi bản, validator chấp nhận cả hai. Mô tả lẫn Anh. Gói phân phối dùng thẻ Việt tôi nhập, chuyển thành #nmnhun, #lch, #khoahc | Cần biên tập. Không đo hiệu quả SEO | VERIFIED |
| Xuất, utils/export-pack-service.js | Hai gói Markdown và JSON, mỗi gói 5 nền tảng. Có đường dẫn tệp trên máy, không thấy URL USNO trong hai gói thử | Có thể dừng trước khi đăng. Phải giữ media và nguồn riêng. Đường dẫn đóng gói không bảo đảm file di động | VERIFIED |
| Sửa và phục hồi | Đổi tiêu đề và câu 3, propose cùng mã giữ bản cũ, buildExportPack với writeFiles=false trả tiêu đề mới nhưng vẫn trỏ clip cũ. Tạo mã R2 riêng rồi chạy lại SEO, thumbnail, đề xuất, dựng và xuất | R1/R2 còn đủ do bộ thử tách mã. GenerationRecoveryService thử lỗi 503 giả lập, lần 2 thành công, gọi lại dùng checkpoint trong RAM | VERIFIED trong bộ thử, NOT_TESTED sau khi khởi động lại |
| Lịch và đăng, agents/publishing-scheduling-agent.js | Mã duyệt Short kiểm xác nhận, duyệt nguồn, bằng chứng, trạng thái đã render. Mã đăng dùng OAuth và videos.insert | Chỉ đọc mã. Mốc đề xuất nội bộ không tạo lịch thật. Không gọi approve, không tài khoản | NOT_TESTED vận hành |
| Đánh giá, agents/analytics-optimization-agent.js | Mã lấy chi tiết video và reports.query | Cần API và quyền kênh, không có dữ liệu người xem trong phép thử | NOT_TESTED vận hành |

## Điều kiện và lệnh tái kiểm

Node 24.3.0, FFmpeg 8.0.1, Piper 1.9.2 với vi_VN-vais1000-medium đã có tại máy. Cài riêng sharp 0.34.5, chalk 4.1.2, winston 3.17.0, openai 6.45.0 trong 17,477 s bằng npm --ignore-scripts. Một lần cài nhầm phiên bản do lỗi đọc lockfile tốn thêm 16,179 s trong deps10, không dùng. Bổ sung replicate 1.4.0, axios 1.11.0 cùng gói trên mất 6,286 s. Thiếu pathvalidate ở Piper CLI, cài riêng 3.3.1, thời gian UNKNOWN. SDK có mặt do phụ thuộc import, không cấu hình khóa hoặc gọi dịch vụ AI. UNKNOWN thời gian tải source, viết và duyệt, RAM đỉnh, quota native.

Từ runs/s8, thư mục 10 là mã upstream. Đây là các lệnh thử trên máy, không phải lệnh cài ứng dụng. Chạy lại sẽ ghi lại đầu ra local, nên giữ từng bản nếu so sánh.

~~~powershell
$env:NODE_PATH="$PWD/lib10/node_modules"
$env:PYTHONPATH="$PWD/libpy10;$PWD/../vo/libs"
$env:PYTHONUTF8='1'
$env:PATH="$PWD/../vo/libs/bin;$env:PATH"
python -B input10.py
node run10.cjs
node controlled.cjs
node talk.cjs
node narrated.cjs
python -B verify10.py
python -B play.py r1-short.mp4 r2-short.mp4 voiced.mp4
~~~

Tạo nguồn hình 7,096 s. R1 và R2 là phép sửa không tiếng, xuất lần lượt 28,433 và 36,232 s, không tính các khâu trước. Bài thử giọng riêng dùng bản lời rút gọn, không ghép giả vào số đo R2. Piper 14,921 s, phối thủ công bằng FFmpeg 0,843 s, dựng dọc 32,133 s. Thời gian mỗi bước là một lần chạy, không dùng để suy ra lợi thế tốc độ.

Phát tự động Chrome 1×, xem trực tiếp khung theo mốc, nghe riêng toàn bộ bản âm thanh trích từ MP4 có lời. Rà mốc tiếng theo cửa sổ 20 ms RMS trên −40 dBFS. Tín hiệu cuối tới 16,90 s ở cả nguồn lẫn đích, ASS còn đổi màu từ ở 19,22 s. AAC ra 96 kHz khác cấu hình [48 kHz của genai-video](../../v2/sound.py). Chưa đạt bản đăng. INFERRED giá trị lớn nhất là tái định dạng và gói phân phối có duyệt. Không có căn cứ thay thế QA nguồn, revision hoặc quản trị kênh thật.
