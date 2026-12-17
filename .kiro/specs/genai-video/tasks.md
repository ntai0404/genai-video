# Tasks: genai-video V0.1

## Tổng quan

Một AI coding agent phụ trách kịch bản, hình ảnh, đánh giá và sửa lỗi. Pipeline TypeScript chạy local với Node.js 20+, GiveMotion 0.1.9 và fast-check. Thực hiện các nhóm theo thứ tự, từ kiểm tra môi trường đến kiểm thử tích hợp. Đánh dấu mỗi test bằng `Feature: genai-video, Property N` theo design. Mỗi property chạy ít nhất 100 lần và ghi seed khi lỗi.

---

## 1. Khởi tạo dự án và kiểm tra môi trường

- [x] 1.1 Tạo `package.json` với `givemotion@0.1.9` pinned, `fast-check` và TypeScript. Viết `src/deps.ts` kiểm tra Node.js 20+, phiên bản GiveMotion và chạy `doctor` qua Node với entry CLI đã cài và `ffprobe -version` bằng `spawnSync` (không dùng `shell: true`), trả về danh sách dependency thiếu.
  _Requirements: 8.4_

- [x] 1.2 Viết unit test cho `deps.ts`: giả lập Node 18 → báo lỗi, thiếu ffprobe → báo lỗi, thiếu Chrome (doctor exit 1) → báo lỗi, tất cả pass → `allPresent: true`.
  _Requirements: 8.4_

- [x] 1.3 Dùng chung `src/process-runner.ts` cho các lệnh. Truyền executable và mảng đối số riêng, hỗ trợ đường dẫn có dấu cách, đặt cwd, UTF-8, timeout và giới hạn buffer. Tách stdout, stderr và status. Kiểm thử timeout, signal, thiếu executable và output bị cắt.
  _Requirements: 4.1, 5.3, 8.2, 9.1_

- [x] 1.4 **P16** — Thay đổi tổ hợp Node 20+, GiveMotion 0.1.9, FFmpeg, Chrome và ffprobe. Thiếu thành phần nào cũng phải dừng trước Check. Chấp nhận Chrome ngoài PATH khi doctor tìm thấy.
  _Requirements: 8.4_

**Mốc 1** — `deps.ts` phát hiện đúng mọi dependency thiếu trước khi pipeline khởi động.

---

## 2. Script Generator

- [x] 2.1 Viết `src/script-generator.ts`: hàm `validatePrompt(prompt)` ném `ValidationError` với mô tả ràng buộc độ dài khi `length < 10 || length > 500`. Hàm `generateScript(prompt)` trả về `Script` gồm narrative UTF-8 và 3–10 scene với tổng duration 15–30 s. Dùng cùng hàm `extractKeyNouns`/`extractKeyVerbs` cho cả Script và Review.
  _Requirements: 1.1, 1.2, 1.3_

- [x] 2.2 Hàm `writeScript(script, outputDir)` ghi `script.md` UTF-8 với format `# Video Script / ## Narrative / ## Scenes / ## Metadata` trước khi trả về.
  _Requirements: 1.4_

- [x] 2.3 Kiểm thử đơn vị — 9 ký tự → lỗi, 10 ký tự → pass, 500 ký tự → pass, 501 ký tự → lỗi. Prompt cụ thể → scene count ∈ [3,10]. Tổng duration ∈ [15,30].
  _Requirements: 1.1, 1.2, 1.3_

- [x] 2.4 **P1** — `fc.string({minLength:10,maxLength:500})`, `scenes.length ∈ [3,10]` và `totalDuration ∈ [15,30]`.
  _Requirements: 1.1, 1.2_

- [x] 2.5 **P2** — prompt invalid (length <10 hoặc >500), luôn ném lỗi chứa "length constraint".
  _Requirements: 1.3_

---

## 3. Storyboard Builder

- [x] 3.1 Viết `src/storyboard-builder.ts`: hàm `buildStoryboard(script)` thực hiện clamp mỗi duration về [1,15], tính residual = tổng Script − tổng sau clamp, phân phối phần dư theo thứ tự cảnh, ưu tiên cảnh vốn hợp lệ, dùng số thập phân chính xác không vi phạm [1,15], log mọi điều chỉnh. Kiểm tra residual cuối = 0. Xây dựng entries với `startTime` cộng dồn. `endTime = startTime + duration`. `lastEnd === totalDuration`.
  _Requirements: 2.1, 2.2, 2.3, 2.4_

- [x] 3.2 Hàm `writeStoryboard(storyboard, outputDir)` ghi `storyboard.md` với bảng timeline và dòng **Total Duration** trước khi trả về.
  _Requirements: 2.1_

- [x] 3.3 Kiểm thử đơn vị — `[0.5,7.5,7]` → clamp + residual = 15 s, mọi duration ∈ [1,15]. `[16,4,4]` → `[15,5,4]` giữ tổng 24 s. Không có gap/overlap.
  _Requirements: 2.2, 2.3, 2.4_

- [x] 3.4 **P3** — tạo Script ngẫu nhiên, gọi `buildStoryboard`, `entries[i].startTime === entries[i-1].endTime`.
  _Requirements: 2.2_

- [x] 3.5 **P4** — gọi `buildStoryboard` với Script ngẫu nhiên, tổng thời lượng cảnh bằng tổng gốc của Script và `totalDuration ∈ [15,30]`.
  _Requirements: 2.3_

- [x] 3.6 **P5** — Chuyển một phần thời lượng giữa hai cảnh trong Script hợp lệ, chạy `buildStoryboard` và kiểm tra từng cảnh trong [1,15], tổng thời lượng không đổi, mọi điều chỉnh được ghi log.
  _Requirements: 2.4_

---

## 4. Source Generator

- [x] 4.1 Viết `src/source-generator.ts`: hàm `generateSource(storyboard)` tạo `index.html` với `data-width="1920"`, `data-height="1080"`, `data-fps="30"`, `data-duration=totalDuration`. Mỗi scene là `<section class="scene" id="s{n}" data-start="{s}" data-duration="{d}">`. CSS nhúng trong `<style>` ở `<head>`. JS dùng `gm.timeline` nhúng trong `<script>`. Loại bỏ phụ thuộc ngoài, chặn CSS import, escape nội dung người dùng và kiểm tra scope `gm.timeline` trên từng scene.
  _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

- [x] 4.2 Hàm `assertCompositionConsistency(html)` tính tổng `data-duration` trên `<section>` từ DOM thực, so với `data-duration` trên `<html>`, kiểm tra `data-start` cộng dồn. Ném lỗi nếu sai.
  _Requirements: 3.7_

- [x] 4.3 Kiểm thử đơn vị — storyboard cụ thể → HTML structure đúng. Không có external CSS/JS tag.
  _Requirements: 3.5, 3.6_

- [x] 4.4 **P6+P7** — `arbitraryStoryboard()`, `data-width/height/fps/duration` đúng. Mọi section có `data-start` và `data-duration` khớp storyboard.
  _Requirements: 3.2, 3.3_

- [x] 4.5 **P8+P9** — `arbitraryStoryboard()`, không có `<link rel="stylesheet">` hoặc `<script src>` trong output.
  _Requirements: 3.5, 3.6_

- [x] 4.6 **P10+P11** — `arbitraryStoryboard()`, tổng `section[data-duration]` = `html[data-duration]`. `data-start[i]` = tổng `data-duration[0..i-1]`.
  _Requirements: 3.7_

**Mốc 2** `script.md`, `storyboard.md`, `index.html` được sinh đúng định dạng và nhất quán.

---

## 5. Check Validator

- [x] 5.1 Viết `src/check-validator.ts` gọi `check index.html --json` qua runner. Đọc `errors`, `warnings` dạng số và mảng `issues` từ stdout. Exit 0 với `ok=true` và 0 lỗi thì ghi số cảnh báo và thời điểm UTC. Exit 1 với `ok=false` và lỗi cụ thể thì ghi từng lỗi và chuyển sang sửa. Trường hợp khác dừng và báo lỗi.
  _Requirements: 4.1, 4.2, 4.5_

- [x] 5.2 Kiểm thử đơn vị — mock exit 0 + warnings → parse đúng. Mock exit 1 + issues → log và return correction trigger. Mock invalid JSON → halt. Mock launch error → halt.
  _Requirements: 4.1, 4.2, 4.5_

- [x] 5.3 **P12** — Mô phỏng 0–6 lần Check lỗi rồi thành công kèm cảnh báo. Không tính lần kiểm tra đầu tiên vào ngân sách sửa. Chấp nhận lần sửa thứ 5 thành công, dừng nếu vẫn lỗi.
  _Requirements: 4.3, 4.4_

---

## 6. Snapshot Preview

- [x] 6.1 Viết `src/snapshot-preview.ts` gọi `snapshot index.html -o snapshot --json`. Mỗi lần chạy dùng thư mục ảnh mới. Exit khác 0 thì ghi hai luồng và thử lại đúng một lần, không trừ lượt sửa. Kiểm tra `sheet.png`, ghép `files` với `times` cùng độ dài, thời điểm hữu hạn, PNG đọc được trong đúng thư mục. Đếm riêng các ảnh cảnh.
  _Requirements: 5.1, 5.2, 5.3, 5.4_

- [x] 6.2 Hàm `checkPerSceneCoverage(entries, files, times)`: với mỗi storyboard entry require ít nhất một `t` thoả `start <= t < end`. Trả về `missingSceneIds`. Bổ sung trung điểm cảnh thiếu bằng `--times` cùng các mốc cũ, kiểm tra lại thời gian thực tế.
  _Requirements: 5.5_

- [x] 6.3 Kiểm thử đơn vị — mock `[exit1, exit0]` → đúng 2 lần call, không tốn correction. `[exit1,exit1]` → dừng sau lần thứ hai, mock malformed payload → halt. Per-scene fixture `[0,8),[8,18),[18,24)` với times `[1,2,18]` → scene 2 missing. `[1,8,18]` → tất cả pass.
  _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

- [x] 6.4 **P13** — Sinh tập thời điểm có mốc trùng và sát biên. Cảnh thiếu mẫu trong `[start,end)` phải kích hoạt sửa Snapshot, tối đa 3 lượt.
  _Requirements: 5.5_

---

## 7. Review QA

- [x] 7.1 Viết `src/review-qa.ts`. Chấm cảnh báo theo các mốc 0, 5, 10 của R6.1, độ phủ từng cảnh 30/0, timing 20/0 theo tổng thực tế trong DOM với sai số tối đa 0,1 giây và nội dung 20/10 theo cùng danh sách khái niệm dùng cho Script.
  _Requirements: 6.1_

- [x] 7.2 Hàm `runReview(prompt, script, storyboard, html, checkResult, snapshotResult)`: yêu cầu Agent xem frame đại diện từng cảnh, ghi timestamp và kiểm tra chủ thể, hành động, khả năng đọc overlay theo prompt. Dừng nếu không xem được ảnh. Tính điểm và kiểm tra nội dung bắt buộc. Nếu `score < 75` hoặc mandatory fail → Review correction. Nếu `score >= 75` và mandatory pass → ghi `review.json` với `reviewScore`, `breakdown`, `mandatoryContentPassed`, `evidence`, `missingConcepts`, `decision`.
  _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 7.3 Kiểm thử đơn vị — `{warnings:0, fullCoverage, timingOk, fullFidelity}` → score=100. Mandatory content missing với score=90 → block Render. `promptFidelity` = 20 khi đủ ý, còn lại 10. Thiếu bằng chứng hình ảnh thì dừng.
  _Requirements: 6.1, 6.2, 6.3_

- [x] 7.4 **P14** — Thử số cảnh báo quanh 0, 5, 10. Giữ nguyên Storyboard và thay tổng thời lượng HTML ±0,11 giây. Kiểm tra từng điểm thành phần, tổng và quyết định chặn nội dung độc lập.
  _Requirements: 6.1_

---

## 8. Edit Loop Controller

- [x] 8.1 Viết `src/edit-loop.ts` theo mục 8 của design. Tính mỗi lần sửa vào đúng bước gây lỗi, giữ bộ đếm 5/3/3 và tổng tối đa 11. Kiểm tra lại trước khi kết luận hết lượt. Ghi bước, cảnh, lỗi, thay đổi, số lần sửa và kết quả vào `edit-log.md`.
  _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [x] 8.2 Hàm invalidation: thay đổi Script → rebuild Storyboard entries bị ảnh hưởng và HTML. Thay đổi timing → update downstream starts. Thay đổi HTML → revalidate R3 rồi Check, Snapshot, Review. Sampling-only → giữ Check, regenerate Snapshot và Review.
  _Requirements: 7.3, 7.4_

- [x] 8.3 Kiểm thử đơn vị — 3 Check failures → `used.Check=3`. 6 Check failures → halt tại iteration 5. Interleave Check(2)+Snapshot(2)+Review(2) → tổng=6 không halt. Check(5)+Snapshot(1) → Check exhausted, Snapshot correction được phép.
  _Requirements: 7.1, 7.5_

- [x] 8.4 **P15** — interleave Check/Snapshot/Review corrections với scripted runner, `used.Check<=5`, `used.Snapshot<=3`, `used.Review<=3`, `sum(used)<=11`. Correction cuối thành công được chấp nhận. Không reuse stale QA sau khi HTML thay đổi.
  _Requirements: 7.1, 7.4, 7.5_

- [x] 8.5 Sửa đúng nguồn lỗi. Kiểm thử chỉnh bố cục tràn, độ tương phản, thời điểm lấy ảnh và nội dung Script bị thiếu. Xác minh không làm mất chữ bắt buộc và không đặt lại bộ đếm.
  _Requirements: 6.2, 7.2, 7.3, 7.4_

**Mốc 3** Edit loop đếm đúng, invalidation đúng, halt đúng điều kiện.

---

## 9. Render Engine

- [x] 9.1 Viết `src/renderer.ts` gọi `render index.html -o output.mp4` đúng một lần sau khi duyệt bản hiện tại. Dùng thư mục job mới. Nếu tiến trình lỗi, exit khác 0 hoặc thiếu file thì ghi đầy đủ log và dừng.
  _Requirements: 8.1, 8.2, 8.3_

- [x] 9.2 Integration test R8.5: render `index.html` từ PoC hai lần sang hai job directory riêng biệt với cùng source và runtime. So sánh `duration`, `resolution`, `fps` đo bằng ffprobe → phải bằng nhau.
  _Requirements: 8.5_

---

## 10. Post-Verification

- [x] 10.1 Viết `src/post-verify.ts`: chạy `ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate -of json output.mp4` bằng `spawnSync`. Parse JSON stdout. Require status 0. Chọn video stream duy nhất theo `codec_type==="video"`, require `codec_name==="h264"`, reject audio stream. Parse `format.duration`, `format.size`, chia hai số trong `avg_frame_rate`. Fail closed nếu missing/non-finite/zero-denominator.
  _Requirements: 9.1_

- [x] 10.2 Hàm `runChecks({width,height,fps,duration,fileSize,expectedDuration})`: `width!==1920||height!==1080` → fail. `|fps-30|>1` → fail. `duration<15||duration>30||Math.abs(duration-expectedDuration)>0.5` → fail. `fileSize<=100_000||fileSize>=50_000_000` → fail. Khi lỗi ghi giá trị đo và ngưỡng, chặn bàn giao. Khi đạt, trả đường dẫn tuyệt đối đến MP4 và ghi `verify.json` với `duration_s, resolution, fps, file_size_bytes, review_score, exit_code:0`.
  _Requirements: 9.2, 9.3, 9.4, 9.5, 9.6, 9.7_

- [x] 10.3 Kiểm thử đơn vị — duration 24.2 s, expected 24.0 s → pass. Duration 14.4 s → fail. `fileSize=100_000` → fail. `fileSize=100_001` → pass. `fileSize=49_999_999` → pass. `fileSize=50_000_000` → fail. Fps 29.5 → pass. Fps 28.5 → fail. Không có audio stream → pass. Audio stream present → fail.
  _Requirements: 9.2, 9.3, 9.4, 9.5, 9.6_

- [x] 10.4 **P17+P19** — `fc.double({min:0,max:60})` × `fc.double({min:15,max:30})` × `fc.double({min:20,max:40})`, `validateDuration` pass iff `|D-E|<=0.5 && 15<=D<=30`. `validateFPS` pass iff `|F-30|<=1`.
  _Requirements: 9.2, 9.4_

- [x] 10.5 **P18** — `fc.integer({min:100,max:4000})` × `fc.integer({min:100,max:4000})`, `validateResolution` pass iff `w===1920 && h===1080`.
  _Requirements: 9.3_

- [x] 10.6 **P20** — `fc.integer({min:0,max:100_000_000})`, `validateFileSize` pass iff `S>100_000 && S<50_000_000`.
  _Requirements: 9.5_

---

## 11. Pipeline Controller

- [x] 11.1 Viết `src/pipeline.ts` với `PipelineController.execute(prompt, outputDir)`. Theo dõi `PipelineState` theo job. Kiểm tra đầu vào và môi trường, chạy Script → Storyboard → Source → Check → Snapshot → Review, điều phối Edit Loop khi cần, rồi Render → Post-Verify. Trả `PipelineResult` kèm số liệu và lỗi nếu có.
  _Requirements: 1.4, 2.1, 3.1, 4.5, 5.5, 6.3, 7.4, 8.1, 9.7_

- [x] 11.2 Integration test Happy Path: prompt 50 ký tự hợp lệ → tất cả stage pass → `output.mp4` tồn tại, `verify.json` đúng schema.
  _Requirements: 9.7_

- [x] 11.3 Integration test Edit Loop Recovery: inject composition error → Check correction lần 5 pass với warnings → Snapshot và Review chạy lại → Render approved.
  _Requirements: 4.3, 7.4_

- [x] 11.4 Kiểm thử tích hợp với lỗi composition tồn tại sau 5 lần sửa. Dừng và báo lỗi kèm `edit-log.md`.
  _Requirements: 4.4, 7.5_

- [x] 11.5 Mô phỏng Render trả exit khác 0 sau phê duyệt. Kiểm tra chỉ gọi một lần, có log và không bàn giao MP4.
  _Requirements: 8.2_

- [x] 11.6 Sửa HTML trong bước Review, xác nhận Check và Snapshot chạy lại. Lỗi mới phải chặn Render.
  _Requirements: 7.4_

- [x] 11.7 Thêm điểm vào CLI local và hướng dẫn chạy. Chạy với `poc/gm/index.html` để kiểm tra JSON thật từ Check và Snapshot, rồi kiểm thử một prompt tiếng Việt với Agent. Xác nhận đầu ra nằm trong thư mục job riêng, không ghi đè PoC.
  _Requirements: 1.1, 4.1, 4.5, 5.1, 5.2, 6.4, 9.7_

**Mốc 4** — Hoàn thành khi chạy được từ prompt đến `output.mp4` và xác minh `verify.json`.

## Bằng chứng kiểm chứng V0.1

Đường dẫn dưới đây tính từ thư mục gốc project. Các job trong `runs/` chỉ có trên máy đã chạy. Xem [README](../../../README.md) để tái hiện.

| Mốc triển khai | Phép kiểm và kết quả |
|---|---|
| 1 · Prompt → MP4 thật | `runs/eclipse/edit-log.md` ghi lần Review loại bản 90 điểm vì lỗi dấu tiếng Việt. Sau sửa, `runs/eclipse/revision-R6z9Hp/verify.json` xác nhận 18 giây, 1920×1080, 30 fps, 2.956.922 byte. |
| 2 · Tính lặp lại và biên | `test/repeat.mjs` chạy Check và Snapshot trên bản sao PoC, 5 cảnh báo và 13 frame. Hai lần render trong `runs/poc-repeat-y3j56b/{A,B}/` cùng 24 giây, 1920×1080, 30 fps. `test/properties.test.ts` bao phủ P1–P20 với seed 2143. |
| 3 · Hồi quy và bàn giao | `npm.cmd test` đạt 18/18 test, gồm cả kiểm thử controller bằng runner giả lập. Job thật `runs/final/revision-tjswlx/` có 13 ảnh, 3 cảnh báo chuyển động chậm và điểm 90. FFmpeg giải mã toàn bộ 540 frame. SHA-256 của MP4 trùng với mốc 1. |

Trong hai job nhật thực, coding agent viết phần sáng tác và trực tiếp xem ảnh. CLI nhận bản nháp và bằng chứng theo từng bước. Kiểm thử controller dùng hàm Author giả lập để tạo tình huống lỗi có thể lặp lại.
