---
name: shot
description: Dựng theo biên
---
# Dựng theo biên · V0.2.1

- Đầu vào — storyboard đã duyệt.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Tính timeline bằng tick ở biên tuyệt đối. Ghi nguồn, lệnh, phiên bản và seed. Kiểm màu, alpha, khung đầu cuối và nối cảnh.
- Đầu ra — timeline.json, shot.json và media.
- Kiểm — Đối chiếu số frame, cue và khả năng ghép.
- Dừng khi thiếu asset hoặc khoảng trống ngoài dự tính.
- Thay thế — xuất frame rời từ editor khác.
- Giữ bản gốc đã ghim làm chuẩn độc lập. Bản dẫn xuất phải khai parent, parentHash, operation đúng giới hạn chỉnh sửa của brief. Đường Python so vùng [x,y,w,h] trong frames [đầu,cuối), ảnh fit nguyên tỉ lệ hoặc đoạn video excerpt cùng FPS từ offset frame. Không che, lật hoặc vẽ lại chi tiết bắt buộc. Thiếu phép đo phù hợp thì BLOCKED.
- Chọn theo [bảng phương pháp](../../README.md#method). Dùng Pillow cho khung đơn giản, GiveMotion cho HTML cần lặp nhanh, [HyperFrames](../../HyperFrames.md) khi cần kiểm layout, motion, zoom chữ, video lồng hoặc WebGL. Không bắt buộc cài engine không dùng.
- Chọn [Montage/EDL](../../Montage.md) cho kho tư liệu thật. Nhập bản gốc và sổ nguồn, kiểm các cắt cứng OpenCV. Khi hòa tan, đặt `--cuts` hoặc `--window`. Dùng SigLIP 2 FP32 offline khi cần tìm theo nghĩa, so hạng hình và hạng có tag, xác nhận đặc điểm, phiên bản và đoạn [in,out) trên nguồn. Không tự chấp nhận hạng đầu.
- Dựng bằng `montage.py plan`, `render --cache ../segments` rồi `montage.bind`. Duyệt lại khi `--replace`. Không đổi FPS ngầm. Đổi CFR qua `nearest` phải kiểm ảnh lặp hoặc bỏ ở biên. Khi hòa hình, giữ cả hai cha trong cùng khoảng và xem khung giao.
- Với lớp chữ đè hình tràn khung, dùng lớp màu và mặt nạ HyperFrames riêng theo [hướng dẫn](../../Montage.md#overlay). Khai `exclude` tối đa 25% trong vùng đối chiếu, tránh che đặc điểm bắt buộc. QA đo từng khung còn thấy, kiểm mốc lân cận và so cả lớp ghép. Nếu không phân biệt được mốc thì đổi đoạn hoặc dừng.
- Với HyperFrames 0.10.63, chốt mốc WAV 48 kHz trước. Phân tách rõ lớp dựng: ưu tiên DOM/SVG cho giao diện, chữ, nhãn và bảng biểu để giữ selector cùng bounding box kiểm chuẩn (`motion`, `snapshot --zoom`); dùng Canvas 2D hoặc Three.js WebGL cho hình học, bản đồ, quỹ đạo và biến hình liên tục. Trong job mới dưới runs/, khai plan.json và hf/index.html cùng biên. Chép vendor đã khóa, giữ thông báo giấy phép, tuyệt đối không CDN. Dùng tên three.min.js. Có thể chép thêm helper offline `v2/hyperframes-kit.js` (giữ nguyên thông báo MIT) khi cần `Easing`, `spring`, `sceneWindow`, `createRng`, `noise2D` hoặc gắn hàm vẽ Canvas vào GSAP timeline. Chạy hyperframes.py lint, check, motion nếu có index.motion.json, snapshot --at 1 --zoom '#title' rồi render. Mặc định SW một worker cho 2D. Dùng --browser-gpu nhất quán cho kiểm và dựng WebGL. Tránh backdrop-filter blur trên video, xem biên chữ và đối chiếu từng đoạn với nguồn. Kiểm log và ảnh, kể cả cảnh báo không chặn.
- Không áp xung nhảy bậc một khung hình lên camera, toàn khung hoặc thân vật thể. Với chuyển động theo nhạc, dùng pha lên lực 2–3 khung tới đúng phách và nhả dần. Giảm biên độ theo kích thước vật thể, ưu tiên nhấn vào chi tiết. Cấm `Math.round` trên chuyển động chậm. Tính tọa độ lẻ từ thời gian tuyệt đối, chỉ lượng tử hóa chỉ số sự kiện. Đo dịch chuyển tại phách và xem cả đoạn ở tốc độ 1×, kể cả khi tăng FPS.
- Khóa thời gian trước khi đăng ký timeline: bám trực tiếp GSAP clock / timeline tuyệt đối (không dùng `requestAnimationFrame` tự trôi hay đồng hồ thực). Chờ `document.fonts.ready` với phông tiếng Việt cục bộ (tuyệt đối không CDN) và `img.decode()`, neo video cục bộ vào track, đối chiếu PTS đầu, cuối và điểm cắt. Dùng bộ phát số ngẫu nhiên deterministic (`createRng`) với seed cố định. Tránh dùng `ctx.fillText` trần trên Canvas 2D khi không có kiểm biên chữ và độ vừa khung — ưu tiên đặt nhãn bằng DOM/SVG hoặc đo biên rõ ràng. Tắt transition tự chạy và điều khiển CSS/GSAP bằng seek. Khi cần lặp byte, dựng hai lần độc lập, so SHA-256 và khoanh vùng khung lệch, nhất là chữ và bóng động. Xem `timingWarnings` trong biên bản. Khi chọn GPU, kiểm `gpu.json`, dừng nếu WebGL2 không xác nhận phần cứng. Ghi chú thực nghiệm trên Intel Iris Xe: cảnh Canvas 2D sơn nhiều lớp có thể nghẽn driver ở chế độ mặc định; khi chẩn đoán, có thể thử tách riêng cờ `--disable-accelerated-2d-canvas` trong khi vẫn giữ WebGL ở ANGLE D3D11 (chưa bật mặc định, cần đo riêng cho từng cảnh). Xem [hướng dẫn](../../HyperFrames.md).
- Dùng hyperframes.bind(plan) để ghim picture.mp4, picture.receipt.json và sample theo shot. Khai riêng quyền nguồn còn thiếu. Giữ voice.json, SRT và cue miệng theo [skill audio](../05-audio/SKILL.md). Không nướng tiếng vào picture. Duyệt cả master đã ghép và đối chiếu từng engine:sN. Dựng lại bằng revision mới khi nguồn hoặc timing đổi.
- Dùng scene.py hoặc nhập picture theo v2/README.md. Khai nguồn hình thực trong visual và shotAssets. Giữ log công cụ ngoài, mẫu có hash và liên kết shot. Nội suy tư thế là thử nghiệm tùy chọn, kiểm riêng từng chỗ che khuất và chuyển động nhanh.

<a id="settei-check"></a>

## Kiểm chéo Settei 360° bằng Agent Vision

Với phim hoạt hình hoặc nhân vật thiết kế nhiều góc, mở trực tiếp cả hai tờ của [từng nhân vật chính](../03-board/SKILL.md#settei) trước khi dựng. Dùng cùng phép kiểm cho mọi engine.

- **A · Hình khối.** So năm dáng 0° / 45° / 90° / 135° / 180° cùng tỷ lệ trên sáu đường gióng. Ở 90° soi sống mũi, gáy và độ rộng tay áo. Ở 135° phải thấy cả lưng và chiều sâu một bên thân. Ở 180° trục gáy, đường may và nút đai phải hợp lý với hai góc bên. Nếu áo che nút, kiểm thêm hình cấu tạo dưới áo. Không lật gương để bù góc thiếu.
- **B · Nhận diện và tiếp xúc.** So đầu ngang với A rồi kiểm khối sọ, hàm và tóc khi ngẩng, cúi. Phóng to sáu biểu cảm, ngón cái, khớp ngón và vị trí nắm/nhả. So góc thẳng và nghiêng của phụ kiện, hướng lưỡi, chắn và chuôi ở cả hai thế nắm. Tính trái/phải theo cơ thể, kể cả khi phụ kiện bị khuất. Loại mọi chi tiết tình huống dính vào mẫu.
- **Chirality tay cầm đạo cụ dài.** Khi kiểm callout tay cầm vũ khí/đạo cụ dài, bắt buộc kiểm đối xứng trái–phải (chirality): đúng tay thuận sát chắn, đúng cặp 1 tay phải + 1 tay trái đối xứng theo hướng mu/lòng bàn tay, trục nắm chéo tự nhiên theo cẳng tay; cấm tư thế tạ ngang 0° hoặc lặp 2 bàn tay cùng bên.
- **Quyết định.** Đặt các nhân vật cạnh nhau để so nét, tỷ lệ và bảng Base / Shadow / Rim. Ghi phiên bản hai tờ, góc đã xem và phát hiện cụ thể. Thiếu, lặp góc, lệch gióng hoặc sai nhận diện thì sửa hoặc sinh lại phần lỗi và kiểm lại cả cặp. Chưa xem được ảnh thì BLOCKED. Chỉ dùng bộ đạt kiểm tra cho shot.

## Nhân vật 2D trong HyperFrames

- Khi cần khớp, chép nguyên [hyperframes-rig.js](../../hyperframes-rig.js) vào `hf/`, giữ cả hai thông báo MIT. Theo [cách gắn rig](../../HyperFrames.md#rig-2d), lấy dáng từ thời gian tuyệt đối. Chân trụ đứng yên trên mặt đất khi hông chuyển trọng lượng. Áp camera sau khi tính dáng.
- Kiểm khung trước, đúng và sau lúc chạm. Nếu IK báo `clamped`, chỉnh tư thế hoặc quãng bước. Giữ chiều dài hai đốt, gắn đạo cụ vào `end` của bàn tay thật, cho tay nhả đúng nhịp.
- Với nhân vật nói, tra cue Rhubarb đã kiểm theo giây tuyệt đối của phim. Tua lùi rồi xem 1× để kiểm miệng, mắt và phản ứng. Chỉ dùng p5.brush ngoại tuyến để tạo sẵn nền khi cần chất liệu cọ.

## Motion graphics có điểm nhìn

- **Phân cấp.** Thu nhỏ khung hình, xem chi tiết nào hút mắt trước. Dành tương phản, cỡ lớn hoặc chuyển động mạnh nhất cho chi tiết cần thấy. Với hai vế so sánh ngang hàng, giữ chung trục và cùng tỷ lệ.
- **Khoảng thở.** Đặt nhãn gần đối tượng, chừa khoảng trống quanh cụm chính. Đọc thử ở 1× trên khung đích có đủ các lớp chữ. Nếu quá dày, cho nhãn hiện lần lượt hoặc đề nghị director rút gọn. Giữ nguyên chữ bắt buộc.
- **Easing theo hành động.** Hãm dần khi cần nhìn rõ điểm đến, tăng tốc khi rời đi. Cho vật bị tác động phản ứng đúng lúc tiếp xúc. Tránh để chữ, nền và chủ thể cùng lắc, trôi hay nảy theo một nhịp lặp.
- **Thử tắt hiệu ứng.** Bỏ glow, gradient hay chớp màu nếu tắt đi mà độ rõ, tín hiệu đổi trạng thái và cảm xúc vẫn giữ nguyên. Soi lại dấu tiếng Việt và chi tiết chính lúc hiệu ứng mạnh nhất.
- **Hậu kỳ quang học & chất liệu WebGL2.** Khi cần chuyển nhịp mượt (`monotone`/`track`), hậu kỳ cel-anime (`celOptical`), nổi gờ sơn dầu (`impastoRelief`) hoặc cấu hình hậu kỳ 3D nhẹ (`threeLightPostConfig`), chép nguyên [hyperframes-cinema.js](../../hyperframes-cinema.js) vào `hf/` và giữ đầy đủ thông báo MIT. Luôn đặt lớp DOM chữ tiếng Việt phía trên canvas quang học để không bị nhòe dấu. Với WebGL2 + DOF/bloom, bắt buộc chạy `--browser-gpu` có `gpu.json` phần cứng (rơi về SwiftShader chậm ~149× trên Intel Iris Xe). Mặc định **tắt** hạt phim động (`grain: false`) ở CRF 16 vì làm tăng >2,5× dung lượng và dễ rớt khung 1×; lưu ý bitrate cao với shader giàu tần số cao như `impasto` và tránh nhồi cảnh quá nặng (kính khúc xạ nhiều lớp, HD-2D quá nhiều pass) lên Iris Xe. Nếu job có `board/STYLE.md`, đối chiếu đúng các mốc trong `Core identity invariants` và không vượt biên `Safe-to-change parameters`.
