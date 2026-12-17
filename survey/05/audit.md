# 05 · code-cartoon

**PASS · Canvas và âm thanh local qua script PoC** · [famfamfam/code-cartoon @ 76ab9f723](https://github.com/famfamfam/code-cartoon/tree/76ab9f72366308a323ac3d3b9c96616db59683c0)

MIT, xem THIRD_PARTY_NOTICES.md cho thư viện đóng gói.

Chọn famfamfam/code-cartoon theo tên chính xác. README.md:70–76,145–176 tách công cụ local khỏi dịch vụ ảnh, giọng và mô hình ngoài. Chỉ dùng skills/code-cartoon/assets/template (scene.js:1–10, cues.js:1–40, index.html:30–45) và scripts/synth_audio.py:465–538. [demo.py](demo.py) thay phần setup Bash của scripts/new_project.sh:62–83 bằng bản sao tạm và thay biến. Không chạy gen.py hoặc tải model. Dùng JS gốc và Playwright bắt Canvas tại từng mốc thời gian, chặn HTTP, FFmpeg mux.

Chạy `python -B demo.py`. [Clip dọc](spark.mp4) · [6 khung](spark.jpg) · [ffprobe](spark.json) · [âm thanh giải mã](listen.wav). H.264 720×1280, 120 frame ở 12 fps, 10 giây, AAC 48 kHz. Kiểm thấy bóng đèn từ nét vẽ tới bật sáng, tiêu đề SPARK. Nghe tiếng bút, click và chùm chuông quanh cue 3,8 s rồi nhạc hộp. Mixer báo −15 LUFS trước mux. Không có thoại. Đây là template vẽ, không phải kiểm chứng rig nhân vật hay model sinh video.

Thử bổ sung sau khi kiểm kê 07 bằng `python -B demo.py --actor`. Codex vẽ thêm nhân vật Canvas, điều khiển chân tay theo thời gian. [MP4](actor.mp4) · [khung hình](actor.jpg) · [probe](actor.json) · [nghe](actor.wav). Nhân vật trắng đi từ trái, đổi vàng và giơ tay theo đèn, cuối sang phải. Cùng cấu hình và cue âm thanh với bản gốc, decode 0. Không có rig tự động.
