---
name: audio
description: Dựng và kiểm lời, nhạc, hiệu ứng và phụ đề theo brief
---
# Giữ rõ lời · V0.2.1

## Chọn đúng nguồn

- Đầu vào gồm brief, nguồn và cue. Khi hình đã chốt, kiểm mốc theo frame và hash bản hình trước khi thu. Khi lời dẫn nhịp, chốt thời lượng từ WAV sau hậu kỳ.
- Nếu cần bản thu xác định, giữ đúng người nói, nội dung, thời điểm và phiên bản. Kiểm nguồn, hash, phép trộn và đối chiếu trên master theo [hợp đồng nguồn](../../README.md#sources). Giấy phép nội bộ chưa rõ ghi UNKNOWN. Không tự tạo giọng thay bản thu bắt buộc.
- Dùng [bảng định tuyến](../../VieNeu.md#routing) cho lời sáng tác. Bỏ `engine` mặc định VieNeu v3 Turbo. Xem `engine`, `language`, `precision` và hash ở từng take. Khi muốn đối chứng dùng `--precision fp32`. Tra [bảng giọng](../../../studies/voice-casting/README.md) và [casting.json](../../../studies/voice-casting/casting.json), thử câu khó. Dấu † cần nghe kỹ hai biên. Chỉ dùng [Piper](../../take.py) dự phòng nếu một giọng đáp ứng brief.
- Chỉ `--enroll` khi xác minh nguồn, người nói đồng ý và có quyền sao giọng đúng phạm vi. Giấy phép dữ liệu mở hoặc quyền phát preset chưa đủ xác nhận đồng ý sao giọng. Dùng một đoạn liền 5–8 giây, ít ồn, không cắt chữ. Nghe mẫu gốc và hai câu mới. Chỉ thêm `--no-denoise` khi đã nghe và xác nhận bản sạch. Kiểm `conditioning` trong hồ sơ riêng ở `runs/local-acting/private-voices`. Không giao mẫu, vector hoặc hồ sơ. Nêu đúng ngôn ngữ đầu vào và đầu ra.

| Tầng | VI | EN, ES và đa ngôn ngữ |
| --- | --- | --- |
| Thuyết minh | `vieneu` CPU tự chọn INT8 khi đủ bộ, FP32 cho cache cũ | `kokoro` CPU FP32, EN `af_heart` hoặc ES `ef_dora` |
| Diễn xuất chọn lọc | `voxcpm2` GGUF CPU + Vulkan, `design` hoặc `vi-neutral` | `qwen3` CustomVoice Q8 CPU, bắt đầu với `Ryan` EN |

- Với hai đường diễn xuất, chỉ định `instruct` riêng cho câu ngắn. Nghe lại lời, đuôi câu, cách nhấn và màu giọng khi ghép với vai khác. Không tự đổi engine giữa hai câu cùng nhân vật mà chưa duyệt lại tính nhất quán.
- Luôn thu local nếu chưa có cho phép gửi cụ thể của người dùng. Worker riêng Kaggle T4 chỉ nhận câu diễn xuất được đánh dấu `kaggle: true` và gọi thêm `--kaggle`. Kiểm cả nội dung `text`, `instruct`, tên preset và ngôn ngữ trước khi gửi. Không gửi profile, mẫu neo hay thư mục job. Thiếu cấu hình, token hết hạn, worker lỗi hoặc không đúng GPU thì dừng, không tự chuyển đường. Kiểm `offline` và `worker` trong log.

## Thu và duyệt

1. Tạo `lines.json` theo [mẫu](../../VieNeu.md). TTS đọc `text` ở speed 1, không dùng style. Riêng VieNeu áp dụng từ điển lần lượt `--dict`, `phoneme_dict.json`, `phoneme_dict` của câu. So phonemes, rồi nghe phát âm. Dùng `caption` nếu chữ cần khác lời đọc. Không đưa tag diễn xuất vào phụ đề.
2. Đặt [tag VI/EN](../../VieNeu.md#cues) trong `text`. Có cười nhẹ, cười phá, cười khẩy, thở dài, hắng giọng, giật mình, nức nở, ngáp, ho, ngập ngừng, trầm trồ và hụt hơi. Mặc định ghép mẫu CC0 đã kiểm hash. `cueBank` tự chọn theo phần lời hoặc đặt `low` / `high`. Có thể thử `cueMatch` bằng `praat` hoặc `rubber` trên riêng mẫu. So mục `composition.segments`, nghe hai phía mối nối và độ hợp vai. Đây là tiếng của người khác. Khi cần đúng người nói, dùng bản thu đã xác minh. Chỉ dùng `cueMode: native` cho đối chứng ba tag cũ của VieNeu. Không ghép trùng bằng `reactions`.
3. Dùng `slot` hoặc `maxSeconds` khi có giới hạn thật. Chạy [local_voice.py](../../local_voice.py) với `--align` khi cần cue miệng. Công cụ lưu WAV thô và WAV mono PCM16 48 kHz đã trim, cân LUFS, giới hạn đỉnh, co giữ cao độ nếu cần trước khi căn miệng. Nếu cần vượt 1,15× thì rút lời hoặc đổi giọng. Không cắt đuôi để lấp slot.
4. Sau khi [cài ASR](../../VieNeu.md#asr), thêm `--asr-model viet-asr --suggest-retry` khi cần so lời Việt. Câu tiếng Anh hoặc Tây Ban Nha cần nghe độc lập. Chọn `viet-asr+pho` nếu chấp nhận chậm hơn để giảm báo nhầm. Kiểm `preflight.transcribedIds`, `retryCandidates`, từng `checks.asr`, `flags` và `composition`. Ưu tiên nghe đầu câu khi có HOT_START hoặc EARLY_ONSET kể cả khi máy chép đúng. Kiểm lại mọi take, cả câu không cờ. Không suy duyệt từ ASR. Trước preview dùng `--retry id1 id2`, nghe và cập nhật `listening.json` theo hash thực. Sau preview lập revision mới.

5. Nghe từng take ở tốc độ 1×. Khi INT8 có tiếng rè, xé, sạn kim loại hoặc nuốt âm, ghi FAIL dù đọc đúng và mức đỉnh đạt. Bắt buộc thu lại câu đó bằng `local_voice.py --retry <id> --precision fp32` (thêm `--align` nếu đang căn miệng) hoặc chọn take sạch có log. Giữ nguyên câu khác. Nghe A/B cùng mức, cả trong ngữ cảnh. Không mặc định FP32 đã hết lỗi. Cập nhật hash và nhận xét từng take trong `listening.json` sau khi nghe.
6. Nếu tiếng gắt chỉ có khi ghép, tách giọng và từng stem để tìm lớp chồng. Hạ riêng phần gõ, dải nhiễu và SFX trùng lời bằng đường gain lên xuống êm, giữ nền sau lời. Kiểm cue, phụ đề, nghe lại WAV riêng, `mix.wav`, master đã mã hóa và bản nghe trong trình phát đích. Không duyệt khi còn nghe rè hoặc chưa kiểm được.

## Tên riêng và khoảng cách thoại

- Nghe ở 1× tên Nhật hoặc tên ngoại ngữ trong **từng câu có tên, trên từng giọng**. So với cách đọc đã chốt. Nếu tên cần một âm như “Mei” bị tách thành “Mê – Y”, đánh FAIL, thử âm lướt liền trong `phoneme_dict.json` và thu lại mọi câu bị ảnh hưởng. Kiểm cả đầu câu gọi tên lẫn cuối câu. Giữ đúng chính tả trong lời, `caption` và SRT. Không ép các tên vốn đa âm thành một âm.
- Nghe lại WAV và bản ghép theo khoảng cách ghi trong storyboard. So A/B cùng giọng, cùng mức nghe. Gọi xa cần lực phóng giọng và khoảng vang hợp cảnh. Nói gần hoặc độc thoại nội tâm cần rõ, ít vang. Chỉ tăng âm lượng không tạo khoảng cách. Không để đuôi vang lấn lời hay khoảng im. Ghi cách đọc, cảm giác xa/gần và quyết định theo ID trong `listening.json`. Nếu đổi từ điển, kiểm lại cả các câu giữ nguyên bằng hash và nghe lại trước khi phối.

## Dựng và kiểm

- Dùng `sound.score` theo [hướng dẫn](../../VieNeu.md) để đưa nguồn đã xác minh, phiếu nghe và các tệp sáng tác đã khai vào `settings.json`. Nhịp mặc định cách 250 ms. Đặt `at`, `slot` hoặc `gap`. Chỉ cho chen lời bằng gap âm hoặc `allowOverlap: true`. Kiểm hai câu vẫn nghe được.
- Với giọng mono, chỉ thêm stem cần thiết. `music` được hạ dưới lời. `fx` là hiệu ứng. `reactions` đặt tiếng cười, thở hoặc phản ứng tổng hợp có nguồn vào `at` hoặc sau một câu. Bỏ hết các tùy chọn trên cho bản chỉ lời. Khi brief không có tiếng, bỏ cả bước làm tiếng. Nguồn stereo dùng đường stereo và kiểm cả hai kênh.
- Chọn SRT rời, chữ gắn hình bằng `typeset` hoặc tắt chữ. So từng dòng `vi.srt`, ngắt câu dài và vị trí hai dòng chồng trên master. Với nhân vật nhìn thấy miệng, dùng `sound.rhubarb` và atlas chín hình A–H/X ở vị trí cố định. Kiểm từng vùng qua MP4. Giữ `mouthPixel` và RMS cho các job cũ. Không suy diễn đạt âm vị từ việc khớp hình.
- Đầu ra gồm WAV, log, cue, stem, mix và phụ đề được yêu cầu. Nghe toàn bộ master, đo sync, đỉnh, LUFS và độ rõ dưới nhạc. Không dùng số đo thay nhận xét nghe nhìn. Khi thu lại phải tính lại cue, miệng, phụ đề, mix và QA.
- Nếu cần xem ngay trong VS Code, dùng Python video chạy `v2/audio_preview.py <master.mp4>` từ gốc repo. Gửi đường dẫn bản MP3 riêng trong `runs/` cùng master H.264 + AAC 48 kHz. Vẫn nghe và QA đúng master.
