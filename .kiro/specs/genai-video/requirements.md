# Requirements Document

## Introduction

`genai-video` là một pipeline **Video-as-Code** cho phép một AI Coding Agent tự sản xuất video motion graphics 15–30 giây từ một text prompt. Agent thực hiện toàn bộ chuỗi: sinh kịch bản, phân cảnh, viết source HTML/CSS/JS, kiểm chứng layout, preview dạng contact sheet, lặp chỉnh sửa và render MP4 cuối cùng. Pipeline chạy hoàn toàn local, không cần backend, database hay model GenAI chuyên dụng; render dựa trên GiveMotion + FFmpeg + headless Chrome.

Phạm vi V0.1: single-agent, local CLI, text prompt → MP4, single HTML file composition.

## Glossary

- **Agent**: AI Coding Agent (ví dụ: Kiro) thực thi toàn bộ pipeline.
- **Pipeline**: Chuỗi 9 bước từ prompt đến MP4 được định nghĩa trong tài liệu này.
- **Prompt**: Chuỗi văn bản tiếng Việt hoặc tiếng Anh người dùng cung cấp để mô tả nội dung video mong muốn.
- **Script**: Tài liệu kịch bản văn bản do Agent sinh ra, gồm narrative và danh sách cảnh (scene list).
- **Scene**: Đơn vị phân cảnh gồm thời lượng, nội dung hình ảnh và text overlay; được biểu diễn trong HTML như một `<section class="scene">` element với `data-start` và `data-duration` attributes.
- **Composition**: File HTML duy nhất chứa toàn bộ scenes, có `data-width`, `data-height`, `data-fps`, `data-duration` attributes trên `<html>` element, và animation logic sử dụng `gm.timeline()`.
- **GiveMotion**: Engine HTML+CSS+JS → MP4 không cần build step; CLI: `npx givemotion check|snapshot|render`.
- **gm.timeline**: Built-in GSAP-like API của GiveMotion, được gọi như `gm.timeline('#scope').to(...).from(...)` để định nghĩa animation cho mỗi scene.
- **Snapshot**: Contact sheet `sheet.png` và các frame tại thời điểm GiveMotion chọn. Số ảnh phụ thuộc composition.
- **Storyboard**: Tài liệu phân cảnh chi tiết: mỗi Scene có timing, visual description và text overlay.
- **MP4**: Video H.264, 1920×1080, 30 fps, không có audio trong V0.1.
- **Exit_Code**: Mã thoát của tiến trình CLI; 0 = thành công.
- **Duration**: Thời lượng video đo bằng giây từ metadata MP4.
- **Resolution**: Chiều rộng × chiều cao tính bằng pixel của MP4.
- **Check**: Phân tích layout và chuyển động bằng `givemotion check index.html --json`.
- **Review_Score**: Tổng điểm cảnh báo, độ phủ từng cảnh, timing và mức độ bám sát Prompt.
- **Edit_Loop**: Vòng lặp Agent tự sửa Composition dựa trên kết quả Check, Snapshot và Review_Score cho đến khi pass.
- **Post_Verify**: Bước đo duration, resolution, file size và kiểm Exit_Code sau khi render xong.
- **ketchup-video**: Skill có sẵn tại `engineering/pstack/skills/ketchup-video/SKILL.md`; dùng làm tham chiếu mô hình "agent kiểm chứng frame trước khi embed video".

## Requirements

### Requirement 1: Script Generation

**User Story:** As a user, I want to provide a text prompt and have the Agent generate a structured script, so that the content and scene breakdown of the video are defined before any code is written.

#### Acceptance Criteria

1. WHEN the user provides a Prompt of 10–500 characters, THE Agent SHALL generate a Script containing a narrative summary and a Scene list with at least 3 and at most 10 Scenes.
2. WHEN the Script is generated, THE Agent SHALL assign each Scene a numeric index starting at 1, a visual description, a text overlay string, and a duration in seconds such that the sum of all Scene durations is between 15 and 30 seconds (inclusive).
3. IF the Prompt is fewer than 10 characters or more than 500 characters, THEN THE Agent SHALL return an error message describing the length constraint and halt the pipeline.
4. THE Agent SHALL output the Script as a UTF-8 text file named `script.md` inside the project output directory before proceeding to Storyboard breakdown.

---

### Requirement 2: Storyboard Breakdown

**User Story:** As a user, I want a detailed storyboard derived from the script, so that each scene has a precise timing plan before source code is written.

#### Acceptance Criteria

1. WHEN the Script is complete, THE Agent SHALL generate a Storyboard file `storyboard.md` containing one entry per Scene with: scene index, start time (seconds from 0), end time, visual description, and text overlay.
2. THE Agent SHALL ensure that in the Storyboard, every Scene's start time equals the sum of all preceding Scene durations, with no gaps or overlaps.
3. THE Agent SHALL ensure the Storyboard total duration equals the sum of all Scene durations from the Script, and that total duration is between 15 and 30 seconds (inclusive).
4. WHEN building the Storyboard, THE Agent SHALL clamp out-of-range durations to [1,15] seconds, redistribute any residual within these bounds to preserve the original Script total, and log every adjustment before writing `storyboard.md`.

---

### Requirement 3: Source Generation

**User Story:** As a developer, I want the Agent to write a single HTML composition file for all scenes, so that the animation can be rendered by GiveMotion without manual coding.

#### Acceptance Criteria

1. WHEN the Storyboard is complete, THE Agent SHALL generate ONE HTML file named `index.html` inside the project output directory containing all scenes as `<section class="scene">` elements.
2. THE Agent SHALL set the following attributes on the `<html>` element: `data-width="1920"`, `data-height="1080"`, `data-fps="30"`, and `data-duration` equal to the Storyboard total duration in seconds.
3. THE Agent SHALL create one `<section class="scene" id="s<index>" data-start="<start>" data-duration="<duration>">` element for each Scene, where `<index>` is the Scene's numeric index (1-based), `<start>` is the Scene's start time from the Storyboard, and `<duration>` is the Scene's duration from the Storyboard.
4. THE Agent SHALL write animation logic inside a `<script>` tag using the `gm.timeline('#s<index>')` API for each Scene, calling `.to()`, `.from()`, and other GSAP-like methods to implement the visual description and text overlay from the Storyboard.
5. THE Agent SHALL embed all CSS styles inside a `<style>` tag in the `<head>` section; no external CSS files are allowed.
6. THE Agent SHALL NOT use any third-party JavaScript libraries other than the GiveMotion built-in `gm` global and standard CSS/GSAP patterns documented in GiveMotion examples.
7. THE Agent SHALL ensure that the sum of all `data-duration` values on `<section>` elements equals the `data-duration` attribute on `<html>`, and that each `data-start` value equals the sum of all preceding scene durations.

---

### Requirement 4: Check and Static Analysis

**User Story:** As a developer, I want the Agent to automatically check the generated composition, so that layout defects are caught before the preview step.

#### Acceptance Criteria

1. WHEN Source generation is complete, THE Agent SHALL run `npx givemotion check index.html --json` in the output directory and capture process status, stdout and stderr separately.
2. IF Check reports composition errors (exit 1 with a valid issues report), THEN THE Agent SHALL log each violation and enter the Edit_Loop before Snapshot. IF the process or report fails without actionable composition errors, THEN THE Agent SHALL halt with diagnostics.
3. WHILE the Edit_Loop is active, THE Agent SHALL apply fixes to `index.html` and re-run the Check command, up to a maximum of 5 iterations.
4. IF after 5 Edit_Loop iterations the Check Exit_Code remains non-zero, THEN THE Agent SHALL halt the pipeline and report the unresolved violations to the user with the exact CLI output.
5. WHEN the Check Exit_Code is 0, THE Agent SHALL record the warning count from stdout (if any), record a check-pass timestamp, and proceed to Snapshot.

---

### Requirement 5: Snapshot Preview

**User Story:** As a developer, I want the Agent to generate a contact-sheet snapshot of the video, so that layout and timing can be visually verified in a single view before full render.

#### Acceptance Criteria

1. WHEN Check passes, THE Agent SHALL run `npx givemotion snapshot index.html -o snapshot --json` in a fresh output location for the current revision and keep the contact sheet and timestamped PNGs.
2. WHEN Snapshot completes, THE Agent SHALL validate the returned `sheet` (nonempty `sheet.png`), paired `files` and `times`, and readable nonempty frame files. IF the report is malformed or artifacts are invalid, THEN THE Agent SHALL halt with diagnostics.
3. IF the snapshot command exits with a non-zero Exit_Code, THEN THE Agent SHALL log the error and retry once; if the retry also fails, THE Agent SHALL halt and report the error to the user.
4. WHEN the Snapshot is generated, THE Agent SHALL count the number of individual keymoment frame files produced in the output directory.
5. IF any Storyboard Scene lacks a frame in its half-open interval `[start,end)`, THEN THE Agent SHALL identify the missing Scenes and enter the Snapshot Edit_Loop for at most 3 corrections. Multiple frames from one Scene SHALL NOT substitute for a missing Scene.

---

### Requirement 6: Review and QA Scoring

**User Story:** As a user, I want the Agent to self-evaluate the composition against a defined rubric before rendering, so that quality issues are resolved automatically without user intervention.

#### Acceptance Criteria

1. WHEN Snapshot verification passes, THE Agent SHALL evaluate the Composition and Storyboard against the following rubric and assign a Review_Score (0–100):
   - Check warnings: 0 warnings = 30 points, 1–5 warnings = 20 points, 6–10 warnings = 10 points, >10 warnings = 0 points.
   - Snapshot coverage: 30 points if every Scene has a frame in its interval, otherwise 0.
   - Timing accuracy: sum of `data-duration` on `<section>` elements equals `data-duration` on `<html>` within ±0.1s = 20 points, otherwise 0 points.
   - Prompt fidelity: 20 points if the Script narrative covers all key nouns and verbs, otherwise 10. Record missing concepts and distinguish explicit mandatory content from optional details.
2. IF the score is below 75 or a required subject, action or overlay is missing, unreadable or contradicted in the Script or corresponding frames, THEN THE Agent SHALL log the breakdown and defects and enter the Review Edit_Loop (up to 3 corrections).
3. WHEN the score is at least 75 and visual and mandatory content checks pass for the current revision, THE Agent SHALL save `review.json` with breakdown, evidence and decision and proceed to Render.
4. THE Agent SHALL inspect representative frames for each Scene against the Prompt and Storyboard, recording timestamps and findings. IF visual inspection is unavailable, THEN THE Agent SHALL halt before Render. The AGIS `ketchup-video` frame inspection pattern is a reference.

---

### Requirement 7: Edit Loop

**User Story:** As a developer, I want a controlled edit loop that corrects defects found during Check, Snapshot, or Review, so that the pipeline is self-healing within defined bounds.

#### Acceptance Criteria

1. THE Agent SHALL track the total number of Edit_Loop iterations across all stages (Check, Snapshot, Review) and SHALL NOT exceed 11 total iterations (5 for Check + 3 for Snapshot + 3 for Review).
2. WHEN entering the Edit_Loop, THE Agent SHALL record which stage triggered the loop, the specific defect description in a log file `edit-log.md`.
3. THE Agent SHALL make the smallest correction to the affected HTML or sampling plan. IF the Script or Storyboard causes a content mismatch, THEN THE Agent SHALL correct that source first and propagate the change to dependent artifacts within the same edit budget.
4. WHEN a correction changes the composition or its upstream inputs, THE Agent SHALL revalidate affected stages from the earliest change through Check, Snapshot and Review. A sampling-only change SHALL invalidate Snapshot and Review. Counters SHALL persist across stage changes.
5. IF a defect persists after evaluating the final allowed correction for its stage or the total limit prevents another correction, THEN THE Agent SHALL halt, finalize `edit-log.md` and report unresolved defects. A successful final correction SHALL be accepted.

---

### Requirement 8: Render MP4

**User Story:** As a user, I want the pipeline to render a final MP4 from the verified composition, so that I receive a playable video file without manually invoking the render toolchain.

#### Acceptance Criteria

1. WHEN Review authorizes the current revision under R6.3, THE Agent SHALL run `npx givemotion render index.html -o output.mp4` in the project output directory and capture the Exit_Code.
2. IF the render Exit_Code is non-zero, THEN THE Agent SHALL log the full CLI output and halt the pipeline with an error report; THE Agent SHALL NOT retry render automatically.
3. WHEN render completes with Exit_Code 0, THE Agent SHALL verify that `output.mp4` exists in the project output directory.
4. BEFORE Check, THE Agent SHALL verify Node.js 20+, GiveMotion 0.1.9, FFmpeg and headless Chrome via `npx givemotion doctor`, and ffprobe via `ffprobe -version`. IF any prerequisite fails, THEN THE Agent SHALL halt with diagnostics.
5. THE GiveMotion render engine SHALL produce a deterministic output: running render twice on the same `index.html` without modification SHALL produce two MP4 files with identical duration, resolution, and frame rate (bit-identical output is not required due to FFmpeg encoding variance).

---

### Requirement 9: Post-Verification

**User Story:** As a user, I want the pipeline to automatically verify the rendered MP4 meets duration, resolution, and file-size constraints, so that I know the output is valid without manually inspecting it.

#### Acceptance Criteria

1. WHEN `output.mp4` is created, THE Agent SHALL use `ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate -of json output.mp4` to measure metadata and verify one H.264 video stream and no audio. Invalid or missing measurements SHALL fail verification.
2. THE Agent SHALL verify that the measured Duration is between 15.0 and 30.0 seconds (inclusive), with a tolerance of ±0.5 seconds relative to the Storyboard total.
3. THE Agent SHALL verify that the measured Resolution equals 1920×1080 pixels.
4. THE Agent SHALL verify that the measured frame rate is 30 fps (±1 fps tolerance).
5. THE Agent SHALL accept file size only when `100_000 < file_size_bytes < 50_000_000` (decimal KB and MB).
6. IF any Post_Verify check fails, THEN THE Agent SHALL log the measured value, the expected constraint, and halt with an error message; THE Agent SHALL NOT deliver the MP4 to the user.
7. WHEN all Post_Verify checks pass, THE Agent SHALL write a summary file `verify.json` containing: `duration_s`, `resolution`, `fps`, `file_size_bytes`, `review_score`, and `exit_code: 0`, then report pipeline success to the user with the absolute path to `output.mp4`.
