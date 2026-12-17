# 04 · cartoon-shorts-kit

**PARTIAL · dùng trực tiếp bộ giải khớp** · [WinkLore/cartoon-shorts-kit @ 168c53569](https://github.com/WinkLore/cartoon-shorts-kit/tree/168c53569d7c27954de164ecb1cb3d7e1672560f)

MIT và LICENSE-mr-omi. NOTICE.md:3–21 ghi nguồn. Không tải texture Poly Haven hoặc chạy Remotion.

package.json:8–29 dùng React, Three, Remotion. kit/character/skeleton.ts:37–50,95–137 nhận điểm neo và giải khớp. motion.ts có nhịp đi và chớp mắt. audio/voice_prep.py:1–14 xử lý giọng đã có. Không cần Claude để gọi hàm TS. PoC không thử cài skill theo môi trường Claude, không tự đăng bài.

Chạy `node rig.mjs` (Node 24 và three 0.170.0 từ 03 thay cho 0.169.0) rồi `python draw.py`. [Rig](rig.mjs) nạp solvePose gốc, xuất [120 pose](poses.json). [Renderer thử](draw.py) dùng Pillow và FFmpeg vẽ nhân vật mới. [MP4](hello.mp4) · [ảnh](hello.jpg) · [ffprobe](hello.json). 720×900, 24 fps, 5 s, im lặng. Cùng gấu áo cam, tay vẫy, hai chân giữ vị trí trong cảnh rộng, chuyển cận ở 2,5 s, đầu và tay thay đổi. Có lúc tay sát tai. Không kết luận về chất lượng bộ dựng Remotion, lip-sync hay giữ danh tính khi sinh ảnh bằng model.
