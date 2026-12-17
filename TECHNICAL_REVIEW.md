# Technical Architecture Review · genai-video

17/12/2026 · Baseline [46a2c03](https://github.com/ntai0404/genai-video/tree/46a2c03cb53eb2dc28cd64d5c8bd710ff6378cc5) · Tài liệu quyết định trước SPEC V0.2

**INFERRED — Đề xuất chọn Agent-agnostic, Skill-driven, Multi-engine Multimedia Production Workspace, chuẩn hóa đầu ra và bằng chứng.** Giữ V0.1 cho motion graphics im lặng. Dùng đường dựng riêng cho cảnh đòi hỏi diễn xuất, ảnh hay âm thanh. Chỉ trích xuất phần dùng chung sau thử nghiệm đổi cảnh và đổi lời thoại. Chưa có căn cứ đầu tư framework plugin hoặc chọn một renderer cho tất cả phim. Căn cứ ở các mục 1, 3, 5 và 6.

**VERIFIED — Điều thay đổi quyết định.** Chính renderer của phim 36 giây chạy lại được từ source, nhưng bộ kiểm V0.1 từ chối phim. Điểm review 100 vẫn có thể nhận với nhận xét “x”. Âm thanh sau mux khớp nguồn mà miệng vẫn động qua khoảng nghỉ 0,925 giây. Xem phép thử T1–T4 bên dưới.

**Quy ước.** VERIFIED là mã đã đọc, phép đo hoặc quan sát trên mẫu được chỉ rõ. INFERRED là diễn giải hoặc đề xuất dựa trên bằng chứng liên kết, chưa phải cam kết. NOT_TESTED là chưa đủ bằng chứng, kể cả khi có tên công cụ trong README. Nhãn ở tiêu đề cột áp dụng cho từng ô của cột đó trừ khi ô ghi nhãn khác. Đường dẫn tương đối tính từ gốc project.

## 1. Phạm vi kiểm tra và khả năng lặp lại

- **VERIFIED T1 · Source.** Đối chiếu [requirements R1–R9](.kiro/specs/genai-video/requirements.md), [design §§1–10](.kiro/specs/genai-video/design.md), [tasks dòng 215 trở đi](.kiro/specs/genai-video/tasks.md), [chỉ dẫn agent](AGENTS.md), [src](src), [test](test), [ví dụ](examples/eclipse.mjs), [hai PoC](poc), [survey](SURVEY_CHECKLIST.md) và [phim](integrated/lantern/README.md). Chạy `node --test dist/test/properties.test.js dist/test/pipeline.test.js` trên dist hiện có, 18/18 đạt. Không rebuild dist. [pipeline.test.ts](test/pipeline.test.ts) có runner giả tạo MP4 “stub”, [properties.test.ts:19](test/properties.test.ts) dùng 100 lần, seed 2143. Test xanh không xác nhận phim đẹp.
- **VERIFIED T2 · Dữ liệu.** Đọc lại 68 tệp theo [manifest](survey/manifest.json), SHA-256 khớp 68/68. Kiểm HEAD 7 clone trong runs/upstream/01–07 trùng SHA ở từng hồ sơ. Chạy `ffprobe -v error -show_streams -of json FILE` và `ffmpeg -v error -xerror -i FILE -f null -` trên 6 MP4 [baseline](artifacts/v0.1), 9 MP4 trực tiếp trong survey/NN, 2 MP4 [lantern](integrated/lantern) và 3 tham chiếu mục 4. Cả 20 giải mã thành công. Không tính chunk .gm-parts. Xem lại mẫu tại 1/6, 1/2, 5/6 của bản nhật thực final, 02, 03 voices, 04, 05 actor, 06, 07 và phim. Nghe lại mẫu 03 từ 0,5 s và phim từ 13 s, mỗi đoạn 5 s. [QA sản xuất](integrated/lantern/qa/review.md) có thêm ba đoạn 12 s. Không tuyên bố xem thủ công từng frame.
- **VERIFIED T3 · Chạy lại.** Sao chép *.py, *.js, stage.html và PNG ở gốc integrated/lantern cùng audio/mix.wav vào thư mục mới dưới runs. Chạy Python [render.py](integrated/lantern/render.py) rồi [finish.py](integrated/lantern/finish.py). Lần đầu bỏ sót audio/timing.json, finish.py:32 lỗi sau khi đã tạo MP4. Bổ sung đúng tệp gốc và chạy lại finish.py thành công. SHA-256 khớp [bản giao](integrated/lantern/qa/checks.json) `c8cdb0c6a4d0758f06c8be97f0108bc051c772b6073e98363a6bfde90ddd05c4`, 21.137.217 byte. Không tạo lại ảnh hoặc mix trong phép đo này.
- **VERIFIED T4 · Kiểm thử ngược.** Gọi measure của [post-verify.ts:3–34](src/post-verify.ts) qua dist với [probe phim](integrated/lantern/qa/probe.json) và expected=36, lỗi đầu tiên là Expected silent H.264. Gọi [review()](src/review-qa.ts) với revision khớp, 3 cảnh, frameTimes [[3,4],[8,9],[13,14]], mỗi cảnh chỉ khai một mốc đầu, finding='x', pass và mandatoryContentPassed true, missingConcepts rỗng, tổng 15/15. Với 0, 10, 11 cảnh báo lần lượt được 100/render, 80/render, 70/edit. Đây là phép thử hàm, không phải yêu cầu bỏ qua R6.4.

### Luồng thực và giả định cần bỏ

| VERIFIED · Điểm kiểm và nguồn | INFERRED · Ý nghĩa |
|---|---|
| [CLI](src/cli.ts) nhận start, preview, edit, review, render. [script-generator.ts:19–79](src/script-generator.ts) lấy concepts và verbs từ Draft. [pipeline.ts:225 trở đi](src/pipeline.ts) nhận Author từ bên gọi. | “Từ prompt” cần agent viết draft và xem ảnh. Không bán lời hứa CLI tự suy luận hoặc gọi model. |
| [Storyboard](src/storyboard-builder.ts) chuẩn hóa thời lượng, [source](src/source-generator.ts) tạo section và gm.timeline. [check](src/check-validator.ts) đọc JSON, [snapshot](src/snapshot-preview.ts) thử tối đa hai lượt và kiểm PNG. [pipeline:109–205](src/pipeline.ts) thêm mốc giữa cảnh thiếu, băm tài liệu, HTML, ảnh và approval. [Edit](src/edit-loop.ts) giới hạn Check/Snapshot/Review 5/3/3 theo job. | Giữ cơ chế từ chối bằng chứng cũ và giới hạn sửa. Phải mở rộng phạm vi băm khi thêm media, timing và voice. |
| [R6](.kiro/specs/genai-video/requirements.md) đòi xem hình. [review-qa.ts:14–62](src/review-qa.ts) tính 30 cảnh báo, 30 coverage, 20 timing, 20 hoặc 10 fidelity. Coverage và timing đã được kiểm trước. Design §7 minh họa evidence thiếu pass mà code yêu cầu. T4 tái hiện điểm cao với mô tả vô nghĩa. | Đổi cách báo cáo thành điểm tuân thủ. Tách đánh giá diễn xuất, nghĩa, cảm xúc và chất lượng bản xuất. Không dùng JSON ví dụ làm fixture chuẩn. |
| [renderer](src/renderer.ts) chỉ gọi render một lần, [post-verify](src/post-verify.ts) chỉ đọc metadata. [pipeline:200–221](src/pipeline.ts) ghi done sau verify. Hai bản nhật thực 540 frame cùng tiền tố SHA 2b80c04723e2, GM và A/B 720 frame cùng efb17f3c9e64. [R8.5](.kiro/specs/genai-video/requirements.md) yêu cầu lặp thông số, không yêu cầu cùng byte. | Hash hữu ích cho truy vết. Không dùng đồng nhất byte làm chuẩn tái sinh ảnh, voice hay chạy khác máy. |

## 2. Technology Stack Matrix

**VERIFIED · 03** — [Source](studies/03/README.md) dùng Canvas chung qua Playwright cho bản dọc và gm.onFrame qua GiveMotion cho bản ngang. [Sáu lượt độc lập](studies/03/bench/README.md) dùng lockfile, không gọi AI khi render. Không cần editor chung cho cả ba PoC.

**VERIFIED · 02** — [Dựng trực tiếp bằng FFmpeg](studies/02/cut.py), libass và drawtext. Dùng lại WAV và score của thử nghiệm 01 cùng ảnh native và [trích đoạn CC0](studies/02/README.md). Không phụ thuộc engine HTML.

**VERIFIED · 01** — [Nguồn và bản dựng](studies/01/README.md) dùng ảnh native, Canvas, Playwright, FFmpeg, NumPy/SciPy. [Piper offline](studies/01/voice/README.md) vi_VN-vais1000-medium xuất chín WAV. Loại 25hours_single-low sau nghe lỗi dấu. Không yêu cầu model này để phát lại.

Bắt buộc trong bảng chỉ áp dụng cho đường chạy ghi ở mỗi hàng. L = [integrated/lantern](integrated/lantern). Mỗi hồ sơ 01–07 dẫn đến commit upstream chính xác, có lệnh, giới hạn và artifact.

| VERIFIED · Phạm vi và công nghệ | VERIFIED · Công việc thực tế và bằng chứng | INFERRED · Quyết định |
|---|---|---|
| V0.1 bắt buộc · Node ≥20 (máy 24.3.0), GiveMotion 0.1.9, Chrome headless, FFmpeg, ffprobe | [deps.ts](src/deps.ts), [process-runner.ts:4–35](src/process-runner.ts), [package](package.json). Node gọi trực tiếp src/cli.js đã resolve, không npx tải lúc chạy. doctor, check, snapshot, render. Review do agent và TypeScript, không thấy gọi gm review trong pipeline. | Giữ phiên bản khóa cho luồng cũ. Tránh biến kiểm tra GM thành điều kiện cho mọi loại shot. |
| V0.1 bắt buộc · HTML/CSS, JS, parse5 7.3.0, pngjs 7.0.0 | [source-generator](src/source-generator.ts) duyệt DOM, [snapshot-preview](src/snapshot-preview.ts) đọc PNG. [Lockfile](package-lock.json) và npm ls --depth=0. | Giữ ở luồng HTML, không ép cảnh quay hay 3D chuyển thành HTML. |
| Build/test · TypeScript 5.9.3, node:test, fast-check 4.11.1, @types/node 22.20.8, @types/pngjs 6.0.5 | [package](package.json), [test](test), T1. Prettier 3.10.3 có cài, việc dùng khi render là NOT_TESTED. | Tái dùng kiểm thử bất biến cho thời gian và trạng thái. Không đưa dev dependencies vào mọi job. |
| PoC cũ tùy chọn · HyperFrames 0.10.46, GSAP 3.15.0 qua CDN | [HTML:6,44–85](poc/hf/poc-video/index.html), [lock](poc/hf/package-lock.json), [MP4](artifacts/v0.1/poc/hf/poc-video/out/hf-poc.mp4). [Báo cáo](poc-report.md) ghi 94,8 s so với GM 41,9 s, 5 so với 13 ảnh. T2 xác nhận hai file 24 s, không tái đo tốc độ này. | Hạ ưu tiên. Hai HTML khác nhau, một cặp thử không chứng minh GM luôn nhanh hơn 2,3 lần hoặc chọn khung tốt hơn. |
| [01](survey/01/audit.md) 3be04a680f · Codex/GPT, skill imagegen, native image_gen | [Ảnh](survey/01/station.png) và ba PNG của L. gpt-image/SKILL.md:20 chỉ dẫn dùng native. Bridge Node chỉ kiểm cú pháp theo hồ sơ. | Dùng trực tiếp khi cần asset mới. Loại wrapper đăng nhập khỏi đường chính. Không coi skill là model. |
| [02](survey/02/audit.md) ca7faa69ef · Python, HTTP localhost, Playwright, Chromium, FFmpeg | scripts/engine/render.py:13–17,87–110 và [JSON](survey/02/clip.json) tạo [chữ động](survey/02/motion.mp4) 5 s 720p24. | Mượn kỹ thuật typography. Cô lập cờ disable-web-security, chỉ input tin cậy. |
| [03](survey/03/audit.md) 87e202fa6f · Node, playwright-core 1.65.2 cài trong clone, Chrome, Canvas, Python NumPy/SciPy, FFmpeg, System.Speech | [run.ps1](survey/03/run.ps1) dùng renderer và mix_master.py của repo, Zira/David thay Edge. [voices](survey/03/voices.mp4) 8 s 1080p24. tts_align.py:112 cho phép im lặng, đo lại fallback.wav peak 0. | Tái dùng mixer, cue, ducking. Loại Edge và fallback im lặng. Kiểm tín hiệu trước mux. |
| [04](survey/04/audit.md) 168c53569d · Node stripTypeScriptTypes, Three 0.170.0 của clone 03, Pillow 12.2.0 | [rig.mjs:5–9](survey/04/rig.mjs) nạp solvePose và sửa import, [draw.py](survey/04/draw.py) vẽ [gấu](survey/04/hello.mp4) 720×900, 120 pose. | Mượn solver, tách phụ thuộc chéo. React/Remotion đầy đủ và kết xuất 3D là NOT_TESTED. |
| [05](survey/05/audit.md) 76ab9f7236 · GSAP 3.15.0 đóng gói, JS Canvas, Playwright, synth_audio.py | [demo.py](survey/05/demo.py) nạp timeline, Codex thêm actor. [Clip](survey/05/actor.mp4) 720×1280 12 fps. | Giữ cho short dọc, vẽ theo cue. Không suy ra rig hay sinh chuyển động tự động. |
| [06](survey/06/audit.md) 393362d1a4 · Bun 1.3.14, npm, puppeteer-core 24.43.1, Chromium, OfflineAudioContext, FFmpeg | tools/render.ts:26,93–115 và template/film.html:526–545. [Phim giấy](survey/06/film.mp4) 12 s, 144 mẫu ra 288 frame. Cài npm riêng do lockfile theo nhật ký. | Tái dùng ngôn ngữ hình ảnh, lịch nhạc và frame hold. Không thêm Bun/Puppeteer mặc định hoặc yêu cầu Opus. |
| [07](survey/07/audit.md) dc4d606b76 · catalog 368 mục | [Index](survey/07/index.json) và [run.ps1](survey/07/run.ps1). [Thư của mẹ](survey/07/letter.mp4) ghép ảnh 01, SVG, GM trực tiếp 720p24, mixer 03 và FFmpeg. | Chỉ tham khảo cách kể chuyện và hình ảnh. Không nhập media hay yêu cầu Claude/Fable. |
| L bắt buộc khi dựng lại hình · Canvas 2D, JavaScript, Python 3.11.9, Playwright 1.58.0, Chromium, FFmpeg 8.0.1 libx264 | [stage](integrated/lantern/stage.html), [fox](integrated/lantern/fox.js), [film](integrated/lantern/film.js), [render](integrated/lantern/render.py). Codex viết hình học, pose và lịch cắt. Chromium raster hóa JPEG .96, Python chuyển frame, FFmpeg CRF 16 yuv420p. Font Segoe UI, Georgia. T3 không cần GM hay 7 clone. | Giữ tùy chọn. Thử PNG trung gian khi nét mảnh quan trọng. Không biến fox.js thành bộ nhân vật mặc định. |
| L âm thanh · PowerShell, SAPI, NumPy 1.26.4, SciPy 1.15.3, FFmpeg AAC 224k stereo 48 kHz, ffprobe | [say.ps1](integrated/lantern/audio/say.ps1), [voices.py](integrated/lantern/audio/voices.py), [score.py](integrated/lantern/audio/score.py), [finish.py](integrated/lantern/finish.py). Subagent viết thoại theo brief, phối nhạc, SFX bằng code. Local tổng hợp mẫu, lọc, đổi cao độ và mux. SAPI chỉ cần khi thu lại, finish cần mix và timing. | Giữ stem và cue, cho phép thay nguồn bằng giọng thu thật có quyền dùng. Không cài TTS như điều kiện của phim im lặng. |


## 3. Creative Freedom và Capability Matrix

**VERIFIED · 03** — [Dọc có tiếng](studies/03/social.mp4) và [ngang im lặng](studies/03/wide.mp4) 16 s, 24 fps. [Vùng chữ](studies/03/bounds.json) đo theo từng layout. [Điểm cắt](studies/03/evidence.json) trùng 120, 240, 312. NOT_TESTED về hiển thị sau đăng.

**VERIFIED · 02** — [Bốn giờ sáng](studies/02/harbor.mp4) 18 s, năm shot, gồm 2,5 s footage. [Hậu kiểm](studies/02/checks.json) phát hiện lệch stem. Kiểm riêng chữ Ờ và khoảng trống phía trên đầu sau sửa. NOT_TESTED về diễn người chuyển động liên tục.

**VERIFIED · 01** — [Ngày con đi](studies/01/anime.mp4) 20 s, 3 góc, 2 ánh sáng, rig chân, miệng theo năng lượng, tiếng Việt và phụ đề. [A/B ba âm tiết](studies/01/voice/README.md) với người thật CC0. [QA âm tính](studies/01/checks.json) đạt cả khi Python -O. [Cận môi](studies/01/viseme.jpg) có chuyển động nhưng không điều khiển theo âm vị. NOT_TESTED về diễn viên đọc đủ kịch bản.

| Khả năng | VERIFIED · Điều thực sự chạy hoặc bị chặn | INFERRED · Đường khả thi | NOT_TESTED · Phần không cam kết |
|---|---|---|---|
| Phong cách và nhân vật | R1–3 và [generator:7–63](src/source-generator.ts) cho tác giả viết CSS và hình nội tuyến, không có mẫu cáo cố định. L dùng cùng một hàm fox cho mọi shot. | Chốt bảng màu, tỷ lệ người, hướng sáng và mẫu góc nhìn riêng theo brief. | Giữ danh tính qua nhiều ảnh sinh độc lập, quay đầu 180°. |
| Anime, hoạt hình 2D | 04 là rig gấu. 05 là Canvas. L có nền anime, nhân vật giấy đa giác chuyển động 2D. 07 là nền tĩnh và SVG. | Dùng ảnh native làm key art, pose chính do họa sĩ hoặc agent duyệt, xen kẽ cel vẽ tay và rig khi phù hợp. | Anime vẽ toàn bộ từng frame, diễn xuất người dài và nhiều góc. |
| 3D, cinematic, chân thực | 04 dùng Vector3 để tính pose. L thay cỡ cảnh, góc nhìn ngang, dịch nền và đổi tỷ lệ. T2 không chứng minh render 3D nội bộ. | Thử Blender local hoặc Three.js cho phối cảnh, cảnh thật từ footage được phép dùng và dựng bằng editor local. | 3D có ánh sáng, occlusion, mô phỏng, người thật chuyển động nhất quán, chi phí render. |
| Motion graphics, explainer, quảng cáo | Nhật thực, 02, 03, 06 đã có chữ, đồ thị, nét vẽ và nhạc. | Giữ GM cho nội dung chữ, dùng lại asset thương hiệu đã duyệt. | Đúng tuyệt đối hình dạng sản phẩm, đọc được trên thiết bị thật và hiệu quả quảng cáo. |
| Kể chuyện, short dọc, meme, ASMR | L có mở nút, cao trào, kết. 05 dọc 9:16, 04 là 4:5. Đã có cue âm thanh. | Dựng riêng vùng chữ và nhịp theo màn hình. Có thể dùng foley thu thật thay tiếng tổng hợp. | 1:1, vùng che UI từng nền tảng, vòng lặp liền mạch, ASMR không gian và tỷ lệ giữ chân. |
| Cấu trúc, thời lượng | T1, [script-generator:35–77](src/script-generator.ts) khóa prompt 10–500 ký tự, 3–10 cảnh, overlay không rỗng, tổng 15–30 s. [normalize](src/storyboard-builder.ts) kẹp từng cảnh 1–15 s và phân bổ lại. L có 7 shot, 36 s. | Tách cảnh kể chuyện khỏi shot dựng. Chọn một cú máy, montage, không chữ hoặc nhiều lớp theo brief. | Tự đổi toàn bộ từ prompt, phim dài nhiều phút. |
| Độ phân giải, FPS, chất lượng | R9 và T4 khóa 1920×1080, 30±1 fps, 15–30 s lệch board tối đa 0,5 s, 100.000 < byte < 50.000.000. GM trực tiếp ở 07 xuất 1280×720/24. [L](integrated/lantern/render.py) khóa canvas 1080p, 864 mẫu/24 và CRF. | Xác định kích thước, FPS, bitrate/CRF, dung lượng và tỉ lệ trước storyboard. Tách số pose/giây khỏi FPS file như 06. | 4K, 60 fps, HDR, GPU, thay tỉ lệ không cần bố cục lại. Cờ trong givemotion@0.1.9 skills/givemotion/references/output.md:16 chỉ là tùy chọn công bố. |
| Âm thanh, nguồn, kỹ thuật | [inspect](src/source-generator.ts) chặn src/href, URL, handler và một số thẻ. Motion do generator ghép to/from. R9 từ chối audio. 07 dùng ảnh và GM ngoài CLI sản phẩm rồi mux riêng. | Tách quyền đọc asset, editor và mixer khỏi định dạng HTML. Cho phép im lặng, BGM hoặc thoại theo brief. | Trộn trực tiếp nhiều track trong GM, tự đổi ngôn ngữ và khớp môi theo prompt. |

**INFERRED — T1–T4.** Hai chỗ khóa khác nhau. V0.1 áp ràng buộc sản phẩm. L thoát ràng buộc ấy nhưng lại gắn cứng thời gian ở film.js, render.py, score.py, finish.py. Sửa prompt đơn lẻ không điều khiển chúng. Không dùng hai implementation để kết luận giới hạn của GPT, HTML hay FFmpeg.

## 4. Quality Gap Analysis

### Ba thử nghiệm mới so với mẫu §4 và khảo sát 05

| VERIFIED · Quan sát và nguồn | INFERRED · Nhận xét và giới hạn |
|---|---|
| [Ngày con đi](studies/01/README.md) có kẹp cam xuyên suốt, từ ánh xanh sang nắng, ảnh bố và nhịp chân. Mẫu noisyb0y1 cũng dùng insert đồ vật rồi đổi cỡ cảnh. | Nhận diện tốt qua cắt dựng nhưng nét mặt lặp, thiếu chuyển trọng lượng. Chưa dùng như chuẩn diễn xuất nhân vật dài. |
| [Bốn giờ sáng](studies/02/README.md) đi từ toàn cảnh đến tay, nước, cá và người. Sửa chữ và khung sau khi xem MP4. Mẫu zodchiii duy trì thuyền qua nhiều cảnh có chiều sâu. | Phân lớp rõ nhưng thiếu liên kết giữa đôi tay và người phía cuối. Tách chất liệu chân thực khỏi khả năng diễn chuyển động. |
| [Cà phê](studies/03/README.md) có cốc làm chủ thể, thìa, hạt, chữ và phản ứng theo bốn nhịp. Cùng phép kiểm hình dọc và ngang. [Mẫu 05](survey/05/actor.mp4) có bóng đèn, nhân vật ở mép dưới, 12 fps. | Chữ và chủ thể dễ theo dõi trên mẫu mới. Hai bố cục có cùng logic chuyển cảnh, chưa chứng minh có thể chuyển mọi engine hoặc đạt hiệu quả mạng xã hội. |

**VERIFIED.** Review đã xem các tấm contact sheet từ MP4, nghe trọn ba bản có tiếng sau giải mã. Duyệt mù do agent xem khung hình không đọc kịch bản. Chưa có người xem thật đánh giá mức hấp dẫn.

### Đối chứng trực tiếp

**VERIFIED — T2.** Chọn ba mediaUrl theo ID từ [catalog đã ghim](https://github.com/mofa-si/awesome-fable-5-2-videos/blob/dc4d606b765b45d1a5e2c46f69f6d5c081db331a/data/collection.json), đối chiếu [danh sách tác giả](survey/07/index.json). Bảng ghi thời lượng video stream, tiền tố SHA-256, khoảng lấy hình bằng FFmpeg fps=1/N, tile=3x3, nghe mono 16 kHz trong 5 s từ mốc ghi. Không đưa media bên thứ ba vào Git.

| Nguồn và mẫu VERIFIED | Quan sát VERIFIED | Bài học INFERRED |
|---|---|---|
| [0kncn](https://x.com/0kncn/status/2119901782482543073) · [MP4](https://bibigpt-apps.chatvid.ai/awesome/fable-5-2/2119901782482543073-video.mp4) · 6aaf65ca211a, 90 s 720p24, N=10, nghe 50–55 | Dù nhãn ghi anime 2D, thấy cầu, bánh tàu, đoàn tàu đổi cấu hình thành chân, khung rất gần rồi rất xa. Tiếng lạch cạch và âm kéo dài. | Dùng insert chi tiết cơ khí và hướng chuyển động để giải thích hành động. Không suy ra engine từ hình. |
| [zodchiii](https://x.com/zodchiii/status/2121231703767478599) · [MP4](https://bibigpt-apps.chatvid.ai/awesome/fable-5-2/2121231703767478599-video.mp4) · 78db59998f88, 60 s 720p24, N=6, nghe 28–33 | Nhận ra thuyền buồm sọc qua cảnh mây, rừng, phố neon, mưa và hành tinh. Hướng nhìn đổi, ánh sáng và khí quyển thay đổi. Nhạc hòa với tiếng nước/gió. | Giữ dấu hiệu nhận dạng, thay chiếu sáng và chiều sâu. L giữ silhouette tốt nhưng màu cáo gần như cố định khi sang trời đêm. |
| [noisyb0y1](https://x.com/noisyb0y1/status/2121580930389123126) · [MP4](https://bibigpt-apps.chatvid.ai/awesome/fable-5-2/2121580930389123126-video.mp4) · c0d89ebafa58, 27,8 s 1080p30, N=3, nghe 6–11 | Cận balô, lưng người, kéo rộng để lộ núi, điểm đường leo và chữ. Nghe câu thoại trên nền nhạc. Nhiều mẫu cuối giữ gần cùng bố cục. | Cỡ cảnh kể được quy mô, không cần làm nhiều chuyển động liên tục. Dùng cận chuông và chân ghì mép cầu trước cú nhảy. |

**NOT_TESTED — Giới hạn đối chứng.** Không có dự án gốc của tác giả để tái dựng, không xác nhận model, số prompt, kỹ thuật hoặc mức can thiệp bằng metadata. Ba ví dụ không đại diện mọi clip trong catalog. Không có thử mù người xem. Không coi cảm nhận là xếp hạng khách quan.

### Chất lượng phim “Nhờ gió về trời”

| VERIFIED · Quan sát và cơ chế | INFERRED · Ưu tiên cải thiện |
|---|---|
| [Hình theo giây](integrated/lantern/qa/film.jpg), [fox.js](integrated/lantern/fox.js). Mặt màu phẳng, đuôi kem, khăn lam giữ nhận diện. Ba phông giàu chi tiết. Không có góc đối diện của cáo. | Thử key art nhiều góc cùng bảng màu, pose chuyển và rim light theo cảnh. So bản vẽ tay, puppet và 3D trước khi chọn. |
| [Cú nhảy](integrated/lantern/qa/leap.jpg) và [film.js](integrated/lantern/film.js). Chân dùng chu kỳ, vị trí sao tính riêng, đuôi lắc quanh hông. [Trước](integrated/lantern/qa/flight-before.jpg) cắt tai, [sau](integrated/lantern/qa/flight.jpg) còn khoảng trống. | Gắn điểm tiếp xúc ở đuôi, khóa chân trụ, kiểm đường cong nhún và tiếp đất. Kiểm vùng an toàn tại cực trị, không chỉ giữa shot. |
| [Cốt truyện](integrated/lantern/README.md) và T2. Thấy rơi, hỏi đáp, nhảy và trở về chòm sao. 03 nghe “cross this river” trong khi hình là Dijkstra/A*, cho thấy demo audio có thể lệch nội dung hình. | Review quan hệ nguyên nhân–hành động, xem bản không tiếng rồi nghe riêng. Dùng animatic để sửa nghĩa trước vòng render đắt. |
| [line5.wav](integrated/lantern/audio/line5.wav), [voices.py:12–19](integrated/lantern/audio/voices.py), [film.js:69](integrated/lantern/film.js), [fox.js:62](integrated/lantern/fox.js). Tại 22.050 Hz, khoảng giữa mẫu vượt 0,6% đỉnh 15115 và 36016, trừ 2511 mẫu trim và đổi tốc độ 1,025 cho 31,058–31,982 s. Cờ talk bật 30,5–32,7 s, miệng vẫn theo sin trong quãng nghỉ. | Đo năng lượng trên voice stem để đóng miệng lúc nghỉ, sau đó thử viseme với căn chỉnh cục bộ. A/B giọng thật được phép dùng với TTS. |
| T3 và [loudness](integrated/lantern/qa/loudness.txt) −16,7 LUFS, −2,9 dBTP. Nghe được hai giọng có nhịp máy, nhạc và gió. [finish.py:28–39](integrated/lantern/finish.py) lấy tương quan mix 1 s trong ±100 ms ở sáu cue, đều 0 ms. Không có ngưỡng loại hoặc độ tin cậy. | Giữ ducking và cue, thêm stem voice/music/FX, kiểm đỉnh, im lặng bất thường, tiếng gió che lời. Đo lệch nội dung và khẩu hình riêng. Không lấy 0 ms làm chứng nhận lip-sync. |


## 5. Bằng chứng riêng của môi trường GPT/Codex, quota và tài nguyên

**VERIFIED · Lượt mới.** Phiên này đã gọi native image_gen tạo [cel](studies/01/sheet.png), giao subagent tạo WAV, benchmark, dựng và duyệt mù, trực tiếp xem và nghe mẫu giải mã. Không thấy công cụ sinh video, TTS hoặc đọc quota trong danh mục phiên. NOT_TESTED về quyền gọi các năng lực đó ở môi trường khác. TTS ở đây chạy local. [Regression từ build sạch](studies/01/README.md) đạt 18/18 và R8.5 hai lần.

| Trạng thái | Phép kiểm 17/12/2026 và giới hạn |
|---|---|
| VERIFIED | Phiên GPT/Codex trực tiếp đọc source, viết phân tích, gọi shell, xem ảnh trích MP4 và nghe WAV qua công cụ phiên. Hai subagent Codex review_native và review_creative chạy thật, cùng quyền phiên, trả vị trí mã, phép thử review và cảnh báo timing. Đã tự kiểm lại T4 và khoảng nghỉ câu cuối. Đây là phân công review. [Hồ sơ sản xuất](integrated/lantern/README.md) ghi vai trò subagent audio trước đó. |
| VERIFIED | Gọi native image_gen trực tiếp một lần trong review, yêu cầu khung dọc stop-motion bằng nỉ với robot giữ đèn. Nhận PNG 941×1672, thấy khăn vàng, đèn xanh và nền biển. Đo bằng ffprobe, SHA-256 4e28f2f6e69af8c097d5bfb056556531c3ffdd8b4671bc4bf69a08894e1d07fb. Đồng hồ phiên 14:11:13–14:11:41 UTC, 28 s. Ảnh test nằm trong lịch sử phiên, không commit. Kết quả dọc gần 9:16, không đúng tuyệt đối. |
| VERIFIED | Không cần API key AI, thuê bao bổ sung hay dịch vụ AI ngoài trong các thử nghiệm review. Truy cập mạng để đọc tham chiếu công khai và Git. Skill imagegen hướng dẫn gọi công cụ. architect, how, why, arena và project-spec chỉ hỗ trợ phân tích hoặc kiểm tra phạm vi. R6.4 nhắc ketchup-video làm mẫu xem frame. Không có bằng chứng các skill đó là module render. |
| NOT_TESTED | ID checkpoint GPT và backend ảnh đã dùng trong lịch sử, quyền từng model có tên trong danh sách, gọi model bằng CLI riêng, ảnh sửa theo reference nhiều lượt, native text-to-video, native TTS/nhạc, nhận video có âm thanh trực tiếp, quota còn lại, token hoặc tiền trên mỗi shot. Không có số đo entitlement từ output. Việc nghe mẫu dùng WAV đã giải mã. |
| VERIFIED | Get-CimInstance báo i7-1165G7, 8 logical CPU, RAM khả dụng theo máy 16.952.647.680 byte, Intel Iris Xe và adapter ảo. T3 chạy một lần với psutil 7.2.2 cộng RSS cây tiến trình mỗi 0,5 s. Render 91,1 s, đỉnh mẫu 837 MiB. Lượt finish thành công 12,1 s, 251 MiB. Tổng hai bước thành công 103,2 s cho 36 s, khoảng 2,87 lần thời lượng phát. Lượt thiếu timing riêng mất 16,1 s. RSS có thể đếm trùng vùng chia sẻ và bỏ qua đỉnh giữa các mẫu. |
| NOT_TESTED | Tổng thời gian từ ý tưởng đến duyệt, công tạo asset và sửa, mức tải GPU, p95, tốc độ nhiều job. Không cộng thời gian sinh ảnh test vào T3. Không suy diễn chi phí subscription bằng 0. |
| INFERRED | Theo dõi riêng số lần sinh/sửa ảnh, lượt agent, thời gian chờ, phút dựng, dung lượng trung gian và lần sửa. Duyệt storyboard nhẹ trước khi gọi ảnh hàng loạt, lưu asset được duyệt và chỉ sinh lại shot thay đổi. Đo song song 1/2 worker trên chính máy trước khi đặt mặc định. Căn cứ T3 và ảnh test. |

**VERIFIED · Tài nguyên lượt mới.** Hai lần gọi sinh ảnh native cho hai bộ cel và ảnh cinematic. Ba PoC dùng chung chín take tiếng Việt. Có subagent độc lập cho thoại, short, đo và duyệt. [Benchmark](studies/03/bench/verified.json) giữ nguyên HTML và tắt cache. Trung vị 1 worker 18,668 s / 515,5 MiB, 2 worker 13,492 s / 1.086,0 MiB, cùng 1.933.544 byte mỗi file. Chưa có chỉ báo quota hay phép đo từ brief đến duyệt trên toàn dự án.

## 6. Architecture Alternatives

**INFERRED — So theo cùng tiêu chí.** Căn cứ T1–T4, phụ thuộc từng đường ở mục 2 và lỗi đồng bộ mục 4. Đây là so sánh thiết kế, không phải benchmark các hệ thống chưa xây.

| Phương án | Tự do sáng tạo | Tái dùng và QA | Chi phí và điều kiện chọn |
|---|---|---|---|
| Mở rộng duy nhất GiveMotion | Thuận cho chữ, DOM, SVG. Ép cảnh quay hoặc 3D qua HTML tăng khâu chuyển đổi. | Tái dùng gần hết V0.1, vẫn cần hậu kiểm audio. | Thấp cho explainer, cao khi nhiều kỹ thuật. Chọn nếu danh mục chủ yếu là motion graphics. |
| Mỗi phim một script tự do | Cao nhất cho thử nghiệm mới. | L chạy được nhưng lặp thông số và không có approval liên kết source. | Ít chuẩn bị, tốn công khi đổi thoại hoặc bàn giao. Giữ cho thử nghiệm. |
| Framework đa engine có plugin, scheduler và scene graph chung | Có thể mở rộng, song scene graph dễ áp đặt mẫu số chung. | Kiểm soát tốt khi có adapter ổn định. Hiện 04–06 cần runtime khác nhau. | Cao. Chỉ cân nhắc khi nhiều job lặp, có dữ liệu về hàng đợi và lỗi tích hợp. |
| **Workspace theo skill, nhiều đường sản xuất, đầu ra chung** | Mỗi shot chọn code, cel, footage, editor hoặc 3D tùy brief. | Dùng lại gate theo revision, asset, timeline, stem và FFmpeg. Không cần tích hợp mọi engine. | Trung bình. Cần hợp đồng thời gian rõ và người/agent duyệt hình tiếng. Phù hợp hai đường T1 và T3. |

## 7. Recommended Architecture

**INFERRED · Theo brief mới.** Mọi agent, IDE, nhà cung cấp, model, engine và template đều có thể thay thế. Skill là hướng dẫn tác vụ có đầu vào, đầu ra, điều kiện chạy và cách kiểm tra, có thể đọc bằng văn bản hoặc thực hiện thủ công. Mỗi môi trường thử một đầu ra thật cho từng năng lực cần thiết, ghi công cụ, phiên bản nếu biết, quota nếu hiển thị, giới hạn và bằng chứng. Ưu tiên AI native và hạn mức thuê bao hiện có, kể cả tạo ảnh, âm thanh, video và agent con khi có. Không giả định quyền từ tên model. Nếu thiếu, dùng tài sản có quyền, phần mềm local hoặc điều chỉnh phương pháp có ghi nhận. Không tự mở API trả phí, không bắt buộc thêm subscription.

**INFERRED · Ranh giới.** Giao tiếp qua brief, tài nguyên, timecode, media, nhật ký và bằng chứng ở dạng đọc được độc lập. Mỗi skill nêu điều kiện đạt, tình huống phải dừng và cách thay công cụ. Một agent có thể làm tuần tự. Chạy nhiều engine trong một phim là tùy chọn. Tên công cụ ở §§1–5 và các PoC chỉ mô tả phép đo tại một môi trường. Không biến danh sách ấy thành điều kiện tương thích. Căn cứ T2–T4.

**INFERRED — Chuẩn hóa việc bàn giao giữa các bước.** Cơ sở là T3 thiếu timing, T4 điểm cao và lỗi miệng ở mục 4. Đây là phân công trách nhiệm đề xuất, không phải schema bắt buộc hoặc code đã có.

1. **Brief và tiêu chí giao.** Agent hoặc người dựng tách nội dung bắt buộc, vùng tự do, ngôn ngữ, kênh phát, aspect, kích thước, FPS hữu tỉ, thời lượng, có/không tiếng, phụ đề, codec và ngân sách. Ghi mặc định đã chọn. Giữ ràng buộc R9 khi chọn profile V0.1. Không bắt mọi video có overlay hoặc thoại.
2. **Thiết kế riêng từng phim.** Chọn phong cách, model sheet, bảng màu, chất liệu, blocking, camera, script, nhịp và nguồn media có quyền. Duyệt animatic có tiếng nháp. Với thoại dẫn nhịp, ưu tiên thu trước, dùng thời lượng đo được để chốt shot.
3. **Một bảng mốc dựng.** Chủ dựng quản lý ID shot và revision, khoảng frame [in,out), FPS, cue theo sample, liên kết thoại, phụ đề, điểm diễn và asset. Đổi giây sang frame tại biên tuyệt đối, lấy hiệu hai biên để tránh tích lũy sai số. Cho phép overlap theo track. Ghi quy tắc khi câu dài ra, không tự ép tốc độ giọng.
4. **Tạo cảnh độc lập.** Agent chính giao brief, mốc vào/ra, ảnh đầu/cuối và thư mục riêng cho từng agent khi có lợi. Có thể trả clip, chuỗi frame, ảnh hoặc stem kèm nguồn và thông số. Một agent duy nhất ráp master. Không mặc định cần nhiều agent. Ưu tiên GM đã có cho chữ, 04/05 cho pose và cue khi đạt thử nghiệm, Canvas L khi hình học đặc thù, kỹ thuật khác qua media xuất sẵn.
5. **Ráp, nghe, xem và sửa.** Tái dùng FFmpeg/ffprobe, phép đo L và kỹ thuật mixer 03. Ràng buộc approval với hash của brief, timeline, asset, mã, font, voice, cấu hình và bản xuất. Khi sửa câu thoại, vô hiệu hóa từ cue bị ảnh hưởng tới shot/phụ đề/mix/QA liên quan. Nếu chỉ đổi BGM, giữ hình đã duyệt. Chỉ công bố master khi QA trên chính MP4 đó đạt.
6. **Ba lớp nghiệm thu.** Kiểm tự động stream, giải mã, khung đen/đứng theo chủ ý, loudness/peak, silence, sync. Review sáng tạo theo hành động và cảm xúc, đọc chữ ở kích thước đích, xem trước/sau cắt và cực trị. Cuối cùng nghe và xem toàn bộ ở tốc độ thường khi công cụ cho phép. Ghi đúng mức đã xem nếu chỉ có mẫu, chưa đủ thì chưa duyệt mục tương ứng.

**INFERRED — Ranh giới tái dùng.** Có thể chia sẻ quy trình nhận brief, bảng mốc, quản lý đường dẫn, fingerprint, lấy mẫu, mux, QA và nhật ký lỗi. Hình học cáo, prompt nền, thiết kế bảng chữ, pose, lựa chọn máy, ca khúc, giọng và edit thuộc từng phim. Không chuyển nguyên script L thành framework và không gắn một thư viện vào lõi chỉ vì một demo đã chạy.

## 8. Technical Risks

| VERIFIED · Rủi ro có dấu vết | INFERRED · Cách kiểm soát |
|---|---|
| T3 tạo MP4 trước khi lỗi timing. [render.py:32](integrated/lantern/render.py) đặt f.wait() trong assert. finish.py dùng assert kiểm media. | Kiểm đủ input trước khi render. Chờ tiến trình và kiểm exit độc lập với assert, thử cả Python -O. Dùng output tạm đến khi có bằng chứng đạt. |
| [process-runner:15–25](src/process-runner.ts) spawnSync 600 s, buffer 16 MiB. finish.py nạp raw frame thu nhỏ trong RAM. | Đo trước khi tăng độ dài, xử lý kiểm tra theo dòng và báo tiến độ. Tránh định mức 4K từ T3. |
| [04](survey/04/rig.mjs), [05](survey/05/demo.py), [07](survey/07/run.ps1) tham chiếu runs/upstream không có trong Git. 06 có vấn đề lock. | Ghim đúng phiên bản, ghi lệnh khôi phục tối thiểu và kiểm clone sạch. Không vendor toàn bộ repo. |
| [01](survey/01/audit.md) không thấy LICENSE gốc, [04](survey/04/audit.md) có NOTICE, [05](survey/05/audit.md) có thư viện bên thứ ba, [07](https://github.com/mofa-si/awesome-fable-5-2-videos/blob/dc4d606b765b45d1a5e2c46f69f6d5c081db331a/MEDIA-RIGHTS.md) tách quyền media. 02 tắt web security, HF dùng CDN. | Chỉ dùng input tin cậy trong môi trường cô lập, khóa mạng cho render, kiểm riêng quyền code/font/giọng/footage trước khi chia sẻ. NOT_TESTED về quyền thương mại của từng tài sản. |
| [T4](src/review-qa.ts) không kiểm được agent thực sự xem ảnh. [QA L](integrated/lantern/finish.py) chỉ ghi lag, không loại kết quả kém. | Lưu timestamp, nhận xét có thể phản chứng và phân biệt thiếu bằng chứng với đạt. Không giao tự động chỉ nhờ điểm. |

## 9. Checklist PoC trước khi chốt SPEC

**Quy ước** · [x] VERIFIED về việc đã chạy phép thử trong phạm vi ghi rõ, không chứng nhận chất lượng phát hành. Ô trống là NOT_TESTED hoặc chưa đủ bằng chứng. INFERRED về tiêu chí đề xuất dựa trên mục 3–8. P0 kiểm tính khả thi kiến trúc. P1 chỉ chặn cam kết tính năng tương ứng.

- [x] **P0 · Đổi brief và đường dựng.** [Cùng nội dung](studies/03/README.md) ra bản GM 16:9 im lặng và bản 9:16 24 fps có thoại từ Canvas hoặc editor. Dùng cùng quy trình QA, không sửa lõi hay ép HTML. So vùng an toàn, chữ và mốc cắt. Căn cứ T4, 05, 07.
- [x] **P0 · Thay thoại.** Tăng một câu 300 ms, giữ các mốc sau và thử khép miệng trong khoảng nghỉ chèn mới. Giữ độ dài khoảng nghỉ câu cuối phim cáo trong phép thử dịch mốc ở cuối mục này, không sửa phim cũ. Phát hiện phụ đề cũ và miệng động khi không nói, ráp lại cue có liên quan. Cố ý lệch stem ±2 frame và 150 ms, kiểm báo lỗi thay vì trả về đỉnh tương quan sai. Căn cứ mục 4.
- [x] **P0 · QA âm tính.** Tiêm WAV câm, frame đen, tai bị cắt, sai hash asset, thiếu timing và lỗi encoder. Không công bố bản lỗi. Tránh đánh trượt cảnh tĩnh hoặc im lặng có chủ đích. Kiểm cả chế độ tối ưu Python. Căn cứ 03, T3 và T4.
- [x] **P0 · Đổi phong cách và kỹ thuật.** Cùng nhân vật qua ba góc và hai ánh sáng. So rig với cel/ảnh tham chiếu native, xen một shot footage hoặc editor. Duyệt mù danh tính, tiếp xúc chân và chiều sâu. Bằng chứng chéo [01](studies/01/feet.jpg) và [02](studies/02/README.md). Hai lượt duyệt mù nhận ra cùng nhân vật qua ba góc và chiều sâu sân ga. Lượt hai thấy đế giày còn phẳng, có cảm giác lướt. Chưa đạt diễn xuất toàn thân. So sánh rig và cel trên hai loại shot, không phải thử A/B cùng một chuyển động.
- [x] **P0 · Lặp trên máy sạch.** Dựng lại một job từ tệp đã pin, không mượn node_modules clone khác. Đo 3 lần với 1 và 2 worker, log peak RAM, thời gian, dung lượng, lần gọi AI và chỉ báo quota nếu có. [Đạt ở cấp môi trường npm cô lập](studies/03/bench/verified.json). NOT_TESTED trên OS vừa cài hoặc máy thứ hai.
- [x] **P0 · Thoại Việt.** A/B giọng thật được phép dùng với giọng offline sẵn có nếu có, so độ rõ dấu, nhịp, cảm xúc và tiếng nền, kiểm viseme ở cảnh cận. Chưa hứa giọng Việt tự động.
- [ ] **P1 · 3D, chân thực và chuẩn phát.** Dùng cảnh camera vòng có che khuất, thử Blender/Three và montage footage thật, so với 2D. Chỉ quảng bá 3D, 4K, 60 fps hoặc nền tảng cụ thể sau test đúng đầu ra.
- [ ] **P1 · Subagent sản xuất.** So cùng brief với một agent và hai agent dựng hai shot. Đo thời gian hợp nhất, lỗi nhận diện và số lượt sửa. Chỉ cân nhắc scheduler nếu việc điều phối lặp lại thành chi phí đo được.

**VERIFIED · Kiểm tra chéo.** Chạy [python -O crosscheck.py](studies/03/crosscheck.py) từ studies/03 đối chiếu bốn master, chín WAV, kết quả tiêm lệch, hai vùng chữ, nguồn và lock của sáu lần render. Thử lại trong RAM khoảng nghỉ câu cuối phim cáo khi dịch đầu vào +300 ms. Khoảng 31,0577–31,9824 s dịch thành 31,3577–32,2824 s, 22 cửa sổ biên độ đều khép. Không dựng lại hoặc thay đổi phim cáo.

**INFERRED — Quyết định hiện tại.** Giữ hướng Agent-agnostic, Skill-driven, Multi-engine Multimedia Production Workspace. Dùng brief, media, mốc thời gian và bằng chứng làm giao diện chung. Qua sáu nhóm kiểm tra P0, có cơ sở để đề xuất phạm vi hẹp gồm dựng theo shot, voice-over Việt có duyệt, xuất đa tỉ lệ, sửa theo cue và QA. Chưa chốt SPEC. Không cam kết viseme, diễn người chân thực liên tục, đa nhà cung cấp đã thử, quota cụ thể hoặc tái lập trên máy mới. Giữ các hạng mục P1 ngoài cam kết.
