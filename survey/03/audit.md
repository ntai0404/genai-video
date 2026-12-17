# 03 · doorlessai/explainer-video

**PARTIAL · render và mix local chạy thật, thay TTS** · [doorlessai/explainer-video @ 87e202fa6](https://github.com/doorlessai/explainer-video/tree/87e202fa6ffae90bac864def87792cfb425f0c62)

MIT. npm ci --ignore-scripts trong bản clone riêng, playwright-core và three. Dùng CHROME_PATH trỏ Chrome Playwright đã có.

README.md:158,206–207 mô tả Codex. core/cli.mjs:113–134 chuyển sang renderExplainer khi đặt duration. Template styles/algorithm-manim-canvas/demo/index.html:98–109 dài 24 s, chuyển cảnh ở 3,7 s. Đã render 8 s đầu, chưa chạy hết các template. Không kích hoạt --voice vì core/audio/tts_align.py:49–52,158–166 dùng dịch vụ Edge. Thử --offline tại Windows tạo SRT và WAV nhưng mẫu PCM toàn 0 do fallback chỉ gọi say trên macOS (111–123). Không dùng phụ đề này cho bản mix.

[run.ps1](run.ps1) dùng Windows System.Speech local Zira và David tiếng Anh. core/audio/mix_master.py:56–132 ghép thoại, giảm nhạc dưới thoại, tổng hợp minimal_pad và 3 cue [SFX](cues.json), FFmpeg mux AAC. Đã xem [6 mốc](voices.jpg) thấy vệt sáng rồi hai đồ thị mở rộng. Đã nghe toàn bộ [audio giải mã](listen.wav) của [MP4](voices.mp4) gồm hai câu hỏi đáp rõ, âm nền nhẹ, tiếng chuông, click và ping. [Đo tương quan](offsets.txt) so đầu file WAV với AAC giải mã tại 16 kHz, hai offset 0,25 và 3,70 s, sai số đo 0 ms. Đây là sync cấp clip, không đo khớp môi hay từng từ. RMS nền khoảng −38,46 dBFS giữa hai câu. [ffprobe](voices.json) H.264 1920×1080, 24 fps, 192 frame, AAC 48 kHz. Chưa thử giọng Việt.
