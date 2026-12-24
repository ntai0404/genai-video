# genai-video · Hướng dẫn vận hành

**Mặc định dùng V0.2.1 cho sản xuất theo yêu cầu.** Tạo từng job, revision và biến thể trong thư mục riêng. Không dùng phê duyệt cũ để giao lại nội dung cần nguồn thật. Đọc [README](README.md) và các skill theo đường dẫn dưới đây. Đây là tài liệu dùng trực tiếp trong repo, không cần cài chúng vào IDE. Chỉ đi theo [V0.1](#v01) khi được yêu cầu hoặc chọn rõ profile cũ đáp ứng đầy đủ brief. Không dùng lệnh `start` của V0.1 để tạo job V0.2.

Chỉ sản xuất theo yêu cầu, không tự mở khảo sát, nâng phiên bản, tạo demo hoặc sửa framework. Không bắt người dùng viết prompt kỹ thuật, tạo JSON, duyệt thay agent hay chuyển nội dung giữa agent. Hỏi khi có mâu thuẫn làm thay đổi mục tiêu, cần quyết định công bố hoặc phải đổi điều kiện bắt buộc. Nếu chỉ tiếp quản, chạy phần **Tiếp quản không dựng phim** của README rồi dừng.

## Role Routing

Đọc [quy trình bàn giao](v2/Agents.md) và đúng thẻ vai. Producer là đầu mối duy nhất trao đổi với người dùng. Phân vai theo yêu cầu thực tế, giữ quyền công bố riêng với bàn giao nội bộ.

| Yêu cầu | Vai và điểm dừng |
|---|---|
| Chốt yêu cầu, chọn nguồn và nhân lực | [producer](v2/agents/producer.md) ghi brief, khả năng đã đo và chọn vai. |
| “Dùng director viết kịch bản” | [director](v2/agents/director.md) kiểm dữ kiện trước, bàn giao storyboard, lời và liên kết nghiên cứu nếu có mẫu. |
| “Dùng audio thu lời” | [audio](v2/agents/audio.md) nghe duyệt, phối và trả WAV, nguồn, phụ đề theo brief và mốc thật. |
| “Dùng visual dựng hình” | [visual](v2/agents/visual.md) nhận mốc và nguồn, dựng nháp, chờ duyệt rồi render. Không tự duyệt. |
| “Dùng qa-critic kiểm bản này” | [qa-critic](v2/agents/qa-critic.md) dùng phiên sạch để xem và nghe master, chỉ viết hồ sơ QA. |
| Yêu cầu một video hoàn chỉnh | Producer lần lượt giao director → audio nếu có tiếng → visual → qa-critic độc lập. Chỉ producer giao gói sau PASS. |

**Gọi lẻ** — Ưu tiên phiên con riêng khi runtime hỗ trợ. Nạp đúng `v2/agents/<role>.md`. Dùng `init --only ROLE` cho job lẻ mới hoặc tiếp tục đúng vai trong sổ có sẵn. Chạy `verify ROLE` trước khi làm, `seal ROLE --session ID` khi đủ đầu ra, rồi dừng và báo kết quả. QA có lỗi dùng `reject`. Không tự mở phần tiếp theo.

**Trọn chuỗi** — Job mới dùng `v2/handoff.py` trong `runs/v2/<job>/`, `init --silent` nếu phim im lặng. Thực hiện kiểm đầu vào và đóng dấu từng vai. Nếu runtime thiếu sub-agent, làm tuần tự với cùng sổ. QA luôn cần phiên mới không kế thừa lịch sử dựng, kể cả khi làm tuần tự. Chưa tách được thì BLOCKED. Producer không tự duyệt, dùng `handoff.py deliver` sau dấu QA PASS. Job cũ thiếu sổ vẫn dùng quy trình gốc.

## Từ yêu cầu đến bản dựng

**Chốt nguồn trước sáng tạo.** Khi người xem cần thấy hoặc nghe một đối tượng có thật, mặc định bảo toàn đúng đối tượng, phiên bản, văn bản, đặc điểm và thời điểm. Tách bản gốc bắt buộc, tệp do người dùng chỉ định, phát biểu cần dẫn chứng và phần được sáng tạo theo từng lần dùng. Tìm và kiểm qua công cụ native, nguồn chính chủ, kho được phép hoặc tệp người dùng. Đọc [hợp đồng nguồn](v2/README.md#sources). Đối chiếu dấu hiệu bằng nguồn độc lập. Lưu thông tin quyền nếu có. Khi render và kiểm thử nội bộ, giấy phép chưa rõ ghi UNKNOWN. Không chặn hay yêu cầu người dùng cung cấp giấy phép chỉ vì thiếu thông tin này. Tải hỏng, sai phiên bản, thiếu căn cứ xác minh danh tính hoặc thiếu phép kiểm thì thử nguồn hợp lệ khác cho đúng đối tượng, nếu vẫn thiếu ghi BLOCKED cho phần phụ thuộc. Không tạo bản thay thế hay thu hẹp brief. Có thể sáng tạo nền, âm nhạc và phần tự do.

**Học cách dựng từ video mẫu.** Nếu người dùng yêu cầu phân tích hoặc học phong cách từ mẫu, mở [reference-study](v2/skills/reference-study/SKILL.md) từ Discover. Dùng [reference.py](v2/Reference.md) để đo cục bộ. Agent xem trực tiếp từng cụm ảnh và nghe các mốc chính trước khi đúc kết. Nếu chỉ phân tích, trả liên kết đến `report.html`, `VIDEO.md` và `blueprint.json` trong `runs/reference/`. Khi có yêu cầu dựng mới, chuyển nguyên tắc và kế hoạch riêng sang Board, chạy `bind` trước preview. Giữ cách ly qua mọi biến thể. Tuyệt đối không dùng tư liệu nghiên cứu làm tài sản hoặc mang theo gói nghiên cứu khi bàn giao. Tư liệu thực sự cần dùng trong phim đi theo quy trình nguồn và Montage ngay từ đầu.

**Chọn phương pháp sau khi hiểu brief.** Áp dụng [bảng quyết định](v2/README.md#method). Ghi vào choice vì sao đường chọn đáp ứng đủ và vì sao bỏ công đoạn khác. Chỉ làm phần cần thiết. Khi đã có bản dựng hình phù hợp, khai picture và visual theo bảng, bỏ scene.py. Giữ log thật khi ghi tên công cụ cụ thể. Tự kiểm sample và đối chiếu trên master. Không chuyển yêu cầu diễn xuất thành slideshow. Không ép rig, tạo ảnh, nội suy, thoại, nhạc, SFX hay phụ đề cho clip không cần chúng.

**Chọn đường dựng hình.** Dùng Pillow (`scene.py`) cho khung đơn giản hoặc ghép pixel, GiveMotion cho HTML cần sửa nhanh, [HyperFrames 0.10.63](v2/HyperFrames.md) cho giao diện, dữ liệu, chữ chạy, video lồng hay WebGL cần soi bằng selector. Với HyperFrames, từ job trong `runs/`, đặt nguồn sạch ở `hf/` và profile ở `plan.json`. Dùng `v2/hyperframes.py` để kiểm, chụp, dựng lớp câm. Mặc định phần mềm một worker cho 2D, thêm `--browser-gpu` cho WebGL sau khi thử trên máy. Không dùng CDN. Chỉ lệnh cài đặt chủ động mới có tùy chọn tải. Dùng `hyperframes.bind` trước `sound.score` hoặc lưu settings cho job câm. Giữ nguyên nguồn thật, shot, grounding và duyệt như mọi bản nhập hình. Chưa kiểm các tệp ngoài thì không khai chúng là sáng tác.

**Kho tư liệu quay thật.** Chọn [Montage/EDL](v2/Montage.md) để tìm, cắt và thay cảnh. Từ thư viện trong `runs/`, chạy `v2/montage_search.py ingest` với thông tin nguồn và SHA-256 từng bản gốc. Dùng mốc tay hoặc cửa sổ khi hòa tan. Chỉ cần SigLIP 2 FP32 khi tìm theo nghĩa. Xem ứng viên ở đầu, giữa, cuối và đối chiếu nguồn trước khi duyệt. Dùng `v2/montage.py plan` rồi `render` và `montage.bind` trước khi phối tiếng. Đặt lớp chữ HyperFrames riêng trên hình tràn khung khi cần. Kiểm vùng còn thấy, cả bản ghép và khung liền kề. Dùng `--replace` trong revision mới. Giữ nguyên đường duyệt và bàn giao của studio.

Số skill dùng để tra cứu. Khi lời quyết định nhịp, chốt take theo skill 05 trước khi chốt timeline ở skill 04.

1. [Discover](v2/skills/01-discover/SKILL.md) và [Brief](v2/skills/02-brief/SKILL.md). Giữ nguyên lời người dùng, tách nội dung bắt buộc, tự do, điều cấm, kênh, khán giả, ngân sách, tiêu chí giao và mặc định có lý do. Xét công cụ native, quota sẵn có, media đã xác minh và công cụ local. Kiểm đầu ra thật đúng loại hoặc bằng chứng còn hiệu lực cùng môi trường. Quota ẩn ghi UNKNOWN. Không chuyển dữ liệu hoặc gọi dịch vụ tính phí ngoài khi chưa được phép. Ghi phương án chọn, phương án loại, số lượt và phần chưa quan sát. Không dùng tên model để kết luận đã có năng lực.
2. [Board](v2/skills/03-board/SKILL.md), [Audio](v2/skills/05-audio/SKILL.md) và [Shot](v2/skills/04-shot/SKILL.md). Viết nội dung và thiết kế riêng theo prompt. Ghép mỗi ý vào shot, hành động, góc máy, nhận diện, mốc cắt và cue. Duyệt lời và đo take trước khi khóa thời gian. Nếu chia việc, giao thư mục riêng cho từng shot, một đầu mối kiểm nguồn, digest, biên và ghép. Có thể thực hiện tuần tự. Không sao chép mẫu cũ để giả lập yêu cầu mới.
3. [Revision](v2/skills/06-revision/SKILL.md), [QA](v2/skills/07-qa/SKILL.md) và [Deliver](v2/skills/08-deliver/SKILL.md). Duyệt hình nháp và tiếng nháp trước bản đủ chất lượng. Chỉ giao khi kiểm kỹ thuật và nghệ thuật đều VERIFIED + PASS cho đúng revision và hash. Ghi rõ phạm vi đã xem nghe, lỗi và giới hạn. Thiếu phép kiểm bắt buộc thì NOT_TESTED + BLOCKED. Không thay duyệt bằng điểm hoặc exit code.

## Đường Python đã kiểm chứng

Lệnh PowerShell dưới đây mô tả một thư mục dựng. Với job có sổ, khởi tạo theo [Agents.md](v2/Agents.md) trước. Từng vai đặt lại biến từ gốc project và làm việc trong thư mục được giao. Dùng cùng đường dẫn job qua các phiên, tuyệt đối không truyền lịch sử cho QA. Đoạn tạo thư mục độc lập dưới đây dùng cho luồng studio cũ. Đặt `$py` thành đường dẫn tuyệt đối Python đã kiểm theo README. Kiểm mã thoát sau **từng** lệnh, dừng khi khác 0. Dùng thư mục làm việc mới cho mỗi revision và biến thể. Không chạy mã nhúng trong prompt. Kiểm duyệt mọi mã, ID và đường dẫn trước khi sử dụng, kể cả mã do subagent viết. `scene.py` chạy với quyền của tiến trình Python.

```powershell
$repo = (Get-Location).Path
$studio = Join-Path $repo 'v2/studio.py'
$job = 'job-' + [guid]::NewGuid().ToString('N')
$work = Join-Path $repo "runs/v2/$job"
New-Item -ItemType Directory -Path $work -Force | Out-Null
Push-Location $work
```

**Agent tự tạo đầu vào UTF-8 không BOM trong thư mục hiện tại.** Xem [settings im lặng](v2/jobs/dawn/revisions/r1/variants/main/settings.json), [nguồn phân cảnh](v2/jobs/hydro/revisions/r2/variants/wide/scene.py), [plan có thoại](v2/jobs/moon/revisions/r2/variants/main/plan.json) và [hợp đồng](v2/contracts.py). `v2/example` minh họa tài liệu sau xử lý, không phải job render.

- `settings.json` cần prompt, goal, required, width, height, fps, seconds, choice. Ghi rõ job, revision, variant và variants nếu có nhiều bản. FPS và giây dùng chuỗi hữu tỉ. `cuts` là các biên frame tuyệt đối từ 0 đến N, mặc định một shot. `inspect` chứa frame cần xem trong [0,N). Lớp thêm ở `layers` cũng cần nhận xét. Mỗi lần đổi timing phải cập nhật cue, shot, mix, miệng và phụ đề liên quan. Theo dõi lượt sửa ngoài CLI bằng sổ revision và ngân sách brief.
- `storyboard.md` mô tả từng shot và cue. Nếu dùng mã cảnh, `scene.py` cung cấp `frame(i,t,w,h)` trả ảnh PIL. Liệt kê visual gồm đầu vào hình đã chọn, additional, rights từng tệp chứa provenance và xác nhận danh tính bắt buộc, giấy phép tùy chọn, shotAssets từng shot và grounding cho mọi ID required. Đường dẫn tương đối. Đọc [ví dụ với media thật](v2/media_check.py) và [fixture sáng tạo](v2/test_support.py). Không dùng quyền hay đánh giá giả lập từ test cho job thật. PASS của tài nguyên xác nhận danh tính. Giữ license, credit, rightsEvidence nếu đã biết.
- Nếu không yêu cầu tiếng hoặc chữ thì bỏ bước tương ứng. Với lời mới được phép sáng tạo, chọn theo [bảng định tuyến](v2/VieNeu.md#routing) từng câu. Bỏ `engine` giữ mặc định VieNeu v3 Turbo trên CPU. Đủ bảy tệp INT8 thì chọn INT8, thiếu bộ này dùng FP32. Đối chứng bằng `--precision fp32`. Tra [bảng chọn vai và các giọng †](studies/voice-casting/README.md) và `casting.json`. Tạo `lines.json` với id, voice, text, speed bằng 1. Đặt từ điển trong `phoneme_dict.json` nếu cần. Từ thư mục job chạy `& "$repo/runs/local-acting/tts/Scripts/python.exe" -B "$repo/v2/local_voice.py"`. Nghe từng WAV, kiểm âm đầu và cuối, dấu, tên riêng, nhịp và cảm xúc. Trước preview, thêm `--retry id` để thu lại riêng câu lỗi, rồi nghe và tính lại cue, phụ đề, mix. Ghi rõ người nói thực tế trong nguồn. Khi cần sao giọng, xác minh nguồn và đồng ý cho đúng phạm vi, giữ hồ sơ ngoài gói. Không dùng giọng tổng hợp thay bản thu gốc bắt buộc.
- Chọn tầng theo ngôn ngữ và nhu cầu diễn xuất. Dùng giọng ổn định trong một vai. Chuyển engine có thể đổi người nói.

| Nhu cầu | Tiếng Việt | Tiếng Anh và ngôn ngữ khác |
| --- | --- | --- |
| Thuyết minh | `vieneu` INT8 hoặc FP32 | `kokoro` FP32, EN `af_heart`, ES `ef_dora` |
| Câu cao trào có `instruct` | `voxcpm2` CPU + Vulkan, `design` hoặc neo tổng hợp `vi-neutral` | `qwen3` CustomVoice Q8 CPU, ưu tiên EN `Ryan`, thử lại khi đổi ngôn ngữ |

- Mặc định thu offline. Chỉ gửi đúng lời diễn, chỉ dẫn và thông tin vai công khai được cho phép lên worker riêng Kaggle T4 khi người dùng đã cho phép cụ thể, dòng có `kaggle: true` **và** lệnh có `--kaggle`. Thiếu cấu hình, token hết hạn hay lỗi worker thì dừng. Không tải profile, bản thu, cue hoặc thư mục job lên đó. Không dùng biến thể giọng riêng trên đường này.
- Trong lời mới, [12 nhóm](v2/VieNeu.md#cues) gồm cười nhẹ, cười phá, cười khẩy, thở dài, hắng giọng, giật mình, nức nở, ngáp, ho, ngập ngừng, trầm trồ và hụt hơi. Dùng tag trong `text`, ví dụ `[cười nhẹ]`. Để `cueBank` tự chọn theo cao độ hoặc chỉ định `low` hay `high`. Thử `cueMatch` bằng `praat` hoặc `rubber` khi cần. Giữ tag ngoài caption và SRT. Mặc định ghép [tiếng CC0 có nguồn](v2/vocal-cues/sources.json). Nghe hai phía mối nối và độ hợp vai. Không thêm lại tiếng đó bằng `reactions`. Khi cần đúng người nói, kiểm nguồn và sự đồng ý sao giọng trước `--enroll`, ưu tiên một đoạn sạch 5–8 giây. Không dùng giấy phép bộ dữ liệu để suy ra đồng ý. Ghi đúng ngôn ngữ tham chiếu và kết quả [đã kiểm chứng](v2/VOICE-VERIFICATION.md).
- Khi cần đối chiếu lời tự động, [cài ASR](v2/VieNeu.md#asr) rồi thêm `--asr-model viet-asr --suggest-retry` hoặc `--asr-model viet-asr+pho --suggest-retry` để kiểm chéo phần tiếng Việt. Xem `engine`, `precision` từng take và `preflight.transcribedIds` để biết đúng câu đã đối chiếu. Đọc `voice.json` ở `preflight`, `checks.asr` và `flags`. Duyệt cả câu không có cờ. Khi nghe xong mới quyết định thu lại, không dùng kết quả ASR để tự cấp PASS.
- Khi thiếu VieNeu và brief cho phép một giọng, dự phòng bằng [Piper](studies/01/voice/README.md) với `& $py -B "$repo/v2/take.py"` ở thư mục mới. Piper không bảo toàn phân vai, từ điển hay clone của VieNeu. Không tự hạ yêu cầu.
- Khi đã khóa hình, dùng `slot: [giây đầu, giây cuối]` hoặc `maxSeconds` cho từng câu. Giữ TTS ở speed 1. [Hậu kỳ](v2/VieNeu.md) giữ WAV thô, trim có đệm, cân âm lượng, co tối đa 1,15× khi cần rồi mới căn miệng. Nếu tràn quá mức, rút lời hoặc chọn giọng phù hợp. Đọc `checks`, `flags` và nghe A/B. Với job mới, ghi `listening.json` gắn hash log và từng WAV đã nghe, thay phiếu sau khi thu lại. Cảnh báo tự động chỉ giúp chọn điểm cần kiểm kỹ.
- Với lời mới, tạo `score.py` ngắn theo [mẫu thoại](v2/VieNeu.md). Đặt `$env:PYTHONPATH = Join-Path $repo 'v2'`, chạy `& $py -B score.py` từ thư mục job. `sound.score` nhận nguồn đã khai, tệp do phiên này sáng tác và phiếu nghe. Công cụ xác minh hash, tạo cue, bổ sung nguồn cho tệp tổng hợp và gắn tài nguyên vào từng shot. Tự xác minh tài nguyên bên ngoài và khai grounding theo từng yêu cầu. Không mặc định tệp thiếu nguồn là sáng tác.
- Đặt `at` khi cần mốc tuyệt đối, để trống khi muốn xếp nối hoặc dùng `gap` tính bằng giây. Chồng lời chỉ khi khai rõ `gap` âm hoặc `allowOverlap: true`. Giữ `text` cho giọng và `caption` cho phần hiển thị. Nếu có nhân vật nói tại vị trí cố định, dùng `--align`, `mouthTracks` và bộ hình miệng để ghép và kiểm từng frame. Job cũ dùng `mouth: true` và `mouthPixel` vẫn theo phép kiểm RMS.
- **Chỉ giọng và phụ đề.** Bỏ `music`, `fx` và `reactions` khi gọi `sound.score` hoặc `sound.mix`. Đường mono tạo `speech.wav`, `mix.wav` và phụ đề cần dùng, không thêm stem câm. Dùng `captions="sidecar"` cho SRT rời, `"burned"` kèm `typeset` trong scene cho chữ gắn hình, `False` khi không có chữ. Chỉ thêm nhạc, hiệu ứng hoặc phản ứng có nguồn khi phù hợp. Nghe cả mix và master, kiểm phụ đề khi hai người nói cùng lúc. Các profile khác theo [hướng dẫn sản xuất](v2/README.md).

Với sổ bàn giao, visual chạy preview và render, director duyệt nháp. Sau dấu visual, chỉ qa-critic ở phiên sạch chạy qa và review, kể cả khi người dựng đã tự xem hình. Khi review báo lỗi, giữ phiếu và dùng `reject` theo [hướng dẫn](v2/Agents.md), không chuyển thẳng sang Gate. Producer chỉ dùng dòng đóng gói tương ứng với loại job.

| Bước | Lệnh từ thư mục dựng | Điều kiện để tiếp tục |
|---|---|---|
| Xem nháp | `& $py -B $studio preview` | So brief, asset-manifest, capability-log, timeline và shot.json với nguồn. Xem preview.jpg theo frame trong preview.json, nghe mix nếu có. |
| Duyệt nháp | `& $py -B $studio approve` | Điền verdict, evidenceLevel, finding và mốc vào preview-review.json sau khi kiểm. Giữ snapshot. FAIL hoặc BLOCKED thì dừng. |
| Dựng | `& $py -B $studio render` | Chỉ khi đã duyệt. Có thể truyền thêm thư mục làm việc cũ còn visual.mp4 và revision.json để tái dùng hình khi chỉ đổi nhạc và fingerprint khớp. |
| Đo | `& $py -B $studio qa` | Đọc technical.json, xem frames.jpg, kiểm điểm nối, cực trị, chi tiết bắt buộc, chữ và chuyển động trực tiếp trên master. Nghe toàn bộ tiếng từ MP4 nếu có. |
| Duyệt nghệ thuật | `& $py -B $studio review` | Chép review-form.json thành observations.json. So nguồn với chính master, điền từng checks gồm verdict, evidenceLevel, finding, frame khi có. Ghi cả lỗi. Không suy PASS từ nhận xét. |
| Xác minh | `& $py -B $studio gate` | Chỉ VERIFIED và PASS ở mọi mục bắt buộc còn hiệu lực cho đúng master. verify riêng chỉ kiểm kê. |
| Đóng gói có sổ | `& $py -B "$repo/v2/handoff.py" --job $jobRoot deliver --session $session` | `$jobRoot` là đường dẫn tuyệt đối đến thư mục chứa sổ. Chỉ ID của producer ban đầu, sau dấu QA PASS. Kiểm master tại `delivery/revisions/<revision>/variants/<variant>/` trong job. |
| Đóng gói cũ không có sổ | `& $py -B $studio deliver $job` | Chọn tên gói mới, không chứa đường dẫn. Với nhiều bản, nối các thư mục làm việc còn lại làm đối số. Cùng jobId, revision và danh sách variants, khác variantId. Kiểm từng manifest. Thư mục .pending là bản chưa giao. |

Nếu cần duyệt trong VS Code hoặc Electron thiếu AAC, chạy `& $py -B "$repo/v2/audio_preview.py" .\master.mp4` từ thư mục job. Gửi đường dẫn bản MP4 có tiếng MP3 trong `runs/` cùng master H.264 + AAC 48 kHz. Kiểm và giao đúng master. Không đưa bản nghe vào manifest.

Khi sửa, tạo revision mới và giữ bản cũ. Nếu tiếp quản giữa chừng, tìm thư mục làm việc thật, so settings, preview, revision và hash với nguồn. Không kế thừa duyệt khi thay đầu vào. Không chỉnh sửa trong `v2/jobs/`. Không đủ dữ liệu thì dựng lại trong thư mục riêng theo [restore.md](v2/restore.md). Cần mã tin cậy và phụ thuộc tương ứng. Kết thúc bằng `Pop-Location` và khôi phục môi trường cũ nếu đã đổi.

Với job cũ không có sổ, nếu cần giữ toàn bộ gói ngoài vùng Git, sau khi gate đạt, chép nguyên thư mục `tools/` của job đã kiểm sang một thư mục mới dưới `runs/`. Từ thư mục job gọi `studio.py deliver` của bản chép đó với Python -B. Gói nằm ở `jobs/` cạnh bản chép. Dùng công cụ hiện hành kiểm lại manifest và hash. Không dùng bản chép khác phiên bản.

Với studio cũ dùng đích mặc định, giao đường dẫn `v2/jobs/<tên-gói>/revisions/<revision>/variants/<variant>/master.mp4`, nguồn, manifest, thông số và giới hạn. Thư mục này nằm trong phạm vi Git, còn `runs/` chỉ là local. Lệnh deliver tạo gói nội bộ, không cấp quyền công bố. Không đưa sản phẩm, prompt riêng tư hoặc credential lên remote khi chưa được phép.

Nếu người dùng cần Shorts, Reels, ảnh bìa hoặc nội dung đăng, sau `deliver` mới chạy `publish_pack.py` theo [hướng dẫn đóng gói](v2/Publish.md) trên đúng biến thể đã duyệt. Chọn điểm cắt theo câu nói và cảnh, kiểm tra vùng nhìn của bản dọc và duyệt chữ tiếng Việt trên cả hai tỷ lệ. Xuất vào thư mục mới dưới `runs/`. Không thay đổi gói nguồn. Báo riêng trạng thái Gate của master, phần cần duyệt của bản dọc và danh sách xác nhận quyền trong `publish.md`. Giữ `HOLD_BEFORE_PUBLIC_UPLOAD` khi chưa đánh giá quyền công bố hoặc còn giấy phép chưa rõ. Dừng tại gói cục bộ.

<a id="v01"></a>

## V0.1 · Chỉ cho pipeline cũ

Khi người dùng yêu cầu tạo video, chính coding agent trong workspace này chịu trách nhiệm sáng tác và xem ảnh. Làm trọn luồng trong [README V0.1](README.md#v01) với thư mục mới dưới `runs/`. Giữ nguyên PoC và các job cũ. Chỉ chạy nguồn do agent kiểm tra, không thực thi mã nhúng trong prompt.

1. Nhận prompt qua CLI `start`. Chuẩn bị `draft.json` UTF-8 theo [Draft](src/script-generator.ts). Tách chủ thể và chi tiết thành `concepts`, hành động thành `verbs`. Viết `narrative` đúng trọng tâm, phân 3–10 cảnh tổng 15–30 giây. Mỗi cảnh có `duration`, `visual`, `textOverlay`, `art` và `motion`. Dùng CSS chung trong `css`.
2. Viết `art` bằng HTML hoặc SVG nội tuyến cho từng cảnh, để CLI tạo h1 từ textOverlay. Mỗi chuyển động là mảng gồm selector trong cảnh, đối tượng thuộc tính, giây bắt đầu trong cảnh và phương thức tùy chọn `to` hoặc `from`. Không thêm JavaScript, URL hoặc tài nguyên ngoài. Tham khảo [ví dụ](examples/eclipse.mjs) và tài liệu GiveMotion cài trong node_modules. Dựng hình theo nội dung mới.
3. Chạy `preview`. Khi cần sửa theo Check hoặc thiếu ảnh, dùng `edit` như README. Đọc kết quả, xem contact sheet và ảnh đại diện từng cảnh. Đối chiếu chủ thể, hành động, chữ, dấu tiếng Việt, tương phản và thay đổi theo thời gian. Không suy ra chất lượng hình ảnh chỉ từ exit code.
4. Viết `evidence.json` gồm `revision`, `missingConcepts` là các ý thiếu trong narrative lấy từ danh sách trên, `mandatoryContentPassed` và `evidence`. Từng mục gồm `scene` đếm từ 1, `t` chính xác từ frameTimes, `finding` mô tả quan sát và `pass` dạng boolean. Thiếu nội dung bắt buộc hoặc chữ không đọc được phải đánh trượt. Không có khả năng xem ảnh thì dừng.
5. Chạy `review`. Nếu cần sửa, ghi rõ nguyên nhân, sửa đúng phần liên quan và kiểm lại. Chỉ `render` khi đã duyệt. Kiểm tra `verify.json` rồi giao đường dẫn MP4, thông số và cảnh báo còn lại. Không yêu cầu người dùng tự soạn JSON hay chuyển kết quả giữa các bước.
