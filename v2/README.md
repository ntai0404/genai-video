# Workspace V0.2

Đọc [SPEC](../.kiro/specs/genai-video-v0-2/design.md). V0.1 chỉ chạy theo README gốc. Với V0.2 dùng từng skill trong skills/ theo số, trước hết lấy prompt và hạn mức. Viết bản nháp trong runs/v2, tách job/revision/variant. Chỉ nhập nội dung tin cậy. Mở tệp ngoài phiên gốc, không cần máy chủ hoặc bộ điều phối. Một chủ dựng kiểm và ghép các shot. Khi chia việc, giao bản brief chỉ đọc và thư mục shot riêng.

## Hợp đồng 1

Bốn ví dụ UTF-8 trong [example](example/) cũng là mẫu trường bắt buộc. jobId, variantId và revision phải khớp. Đường dẫn tương đối từ thư mục biến thể. Dùng số nguyên cho frame và sample, chuỗi hữu tỉ cho thời gian, FPS và tỉ lệ. primary phủ toàn thời lượng trừ gap, tailPause khai báo. overlap cho transition. Cue chỉ giữ mốc gốc. Không tự suy diễn mặc định ngoài brief. Các bản khác phiên bản cần chuyển đổi rõ ràng trước khi đọc.

Từ root dùng Python 3.11, chạy `python -B v2/contracts.py v2/example` và `python -B v2/test_contracts.py -v`. Ví dụ âm tính tạo bằng sửa một trường trong test. Chính sách bằng chứng và quyền theo D2–D3. Không lưu thông tin đăng nhập. Kiểm môi trường lại trước khi dùng mẫu cũ.

## Cross-review tại d3ea7cf

Đã đối chiếu [review §§1–9](../TECHNICAL_REVIEW.md), [7 khảo sát](../SURVEY_CHECKLIST.md) và ffprobe 22 MP4 gồm cả bản trung gian, không tính part. studies/03/crosscheck.py -O đạt 4 master, 9 take, 6 bench và 22 cửa sổ nghỉ phim đèn lồng. R1–3 → D1–3 → T01–06,14 dùng skill và đường thay thế. R4–6 → D2,4,5 → T02,05,06,09,12,14 dùng biên tuyệt đối, nguồn và tiếng duyệt riêng. R7 → D3 → T03. R8–9 → D6–7 → T06–11. R10–12 → D8–9 → T08,11–17. Chi tiết từng AC trong tasks.md.

VERIFIED ở mẫu lịch sử gồm ảnh 01, chữ 02, mix 03, pose 04/05, lớp giấy 06, ghép 07, phim cáo và ba study. Tái dùng kỹ thuật, không nhập repo phụ thuộc runs. Không bắt PoC 24 fps, HTML, Piper hay thời lượng thành chuẩn. INFERRED về chuyển máy. NOT_TESTED cho sinh video native, 3D, âm vị và chuyển động chân thực nâng cao. Không thấy giao diện video, giọng native hoặc đồng hồ quota ở phiên này. Không kết luận về quyền ở máy khác. Không có blocker SPEC.

## Local example route

[Dawn](jobs/dawn/revisions/r1/variants/main/) is a complete example. Source in each package is pinned. Start a new job in runs/v2/<name> with settings.json, storyboard.md and trusted scene.py. See [restore](restore.md). From that directory invoke python -B ../../../v2/studio.py with preview, approve, render, qa, review, then deliver <new-name>. For review supply observations.json containing shots (one finding per shot in order) and audio (listening notes if applicable). Inspect actual decoded frames. The tool records human or agent judgment and cannot establish whether a person looked or listened.

[M2 tests](M2.txt) use copies under runs/v2 and an optimized interpreter, including real FFmpeg probing, mutation during rendering and negative gates. A probe from the original Windows host and a fresh subprocess working in a different directory do not establish OS portability. The example encodes AVC. Other routes retain their own production steps and exchange the same documents. No image model was needed for the shot.

## Sound and edits

[Reef R1](jobs/reef-original/revisions/r1/variants/main/) → [R2](jobs/reef/revisions/r2/variants/main/) reuse the visual bitstream. [Injected faults and controls](M3.txt) include 25 fps signed offsets, a geometric crop test and real mux/decode controls. Mouth evidence concerns amplitude and pause frames only. VO and character use the same local voice with different speed. Follow [voice setup](../studies/01/voice/README.md) only for new takes. Use take.py on lines.json and review each recording before using score.py with v2 on PYTHONPATH. Handovers include all WAVs, so replay does not require TTS. The font is a system dependency, not redistributed. To regenerate this score from scratch use settings.json as plan.json after removing the three auto-added visual entries, with argument alternate for R2. No generation step is required to replay pinned audio.

## Multiple variants

[Hydro](jobs/hydro/revisions/r2/variants/) pairs Pillow and OpenCV rasterization. The latter is an isolated shot made by a subagent, merged by one editor. Both use the same final encoder. The pulse uses an RGBA layer over opaque RGB. See [M5](M5.json) for the cue edit, comparing unencoded RGB at the indicated frame indices. 300 ms silence inserted at sample 28,800 is a deliberate timing hold. Encoding can change unrelated pixels. [Tests](M5-gates.txt) include blocking an incomplete set. From one reviewed working directory use deliver <name> ../otherVariant for a set. Both outputs must declare the same required variants. Keep explicit revisions and an edit log with contracts.revision. This is a skill-led workflow, not an automated scheduler.

For the final acceptance select two independent, unrevealed briefs only after this version is committed. Check against earlier stories, designs, key assets, timelines and masters. A needs VO, dialogue, BGM, SFX, subtitles and a revision. B needs an unrelated silent single shot with no text. Both need explicit decoded-media review at all cuts and key events, and full listening if audio is present. No substitution of PoC files. A workflow change invalidates the pair.
