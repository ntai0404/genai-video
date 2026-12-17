# 02 · huashu-art-motion

**PASS · renderer nguyên bản, một grammar** · [alchaincyf/huashu-art-motion @ ca7faa69e](https://github.com/alchaincyf/huashu-art-motion/tree/ca7faa69ef7fd4e811a097ed4363d04810767157)

MIT. Font đi kèm có điều khoản riêng trong scripts/engine/lib/fonts/LICENSES.md.

SKILL.md:26–28,122–128 và scripts/engine/render.py:17–34,87–110,139–151. Agent viết [clip.json](clip.json), renderer phục vụ localhost, nạp clip.html qua Chromium Playwright, chụp từng khung rồi encode FFmpeg. Có --audio cho file đã có. Không cần gọi trình sinh ảnh, voice hay tài khoản. Trình duyệt upstream dùng --disable-web-security, chỉ thử với input tin cậy.

Chạy từ thư mục này với source ở runs/upstream/02: `python -B ../../runs/upstream/02/scripts/engine/render.py --spec clip.json --fps 24 --out motion.mp4`. [MP4](motion.mp4) · [6 khung](motion.jpg) · [ffprobe](motion.json). Giải mã đủ 120 khung trong 5 s, H.264 1280×720, 24 fps, không audio. Thấy đổi số → chữ MOTION → STORY và highlight. Chữ FRAMES lặp ở thẻ đầu. Chưa kiểm toàn bộ grammar, font tiếng Việt hay trộn thoại.
