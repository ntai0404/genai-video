---
name: audio
description: Dựng và kiểm lời, nhạc, hiệu ứng và phụ đề theo brief
---
# Giữ rõ lời · V0.2.1

## Chọn đúng nguồn

- Đầu vào gồm brief, nguồn và cue. Khi hình đã chốt, kiểm mốc theo frame và hash bản hình trước khi thu. Khi lời dẫn nhịp, chốt thời lượng từ WAV sau hậu kỳ.
- Nếu cần bản thu xác định, giữ đúng người nói, nội dung, thời điểm và phiên bản. Kiểm nguồn, hash, phép trộn và đối chiếu trên master theo [hợp đồng nguồn](../../README.md#sources). Giấy phép nội bộ chưa rõ ghi UNKNOWN. Không tự tạo giọng thay bản thu bắt buộc.
- Với lời Việt được sáng tác, mặc định dùng [VieNeu v3 Turbo](../../VieNeu.md) khi đủ môi trường. Tra [bảng giọng](../../../studies/voice-casting/README.md) và [casting.json](../../../studies/voice-casting/casting.json), thử câu khó. Dấu † cần nghe kỹ hai biên. Chỉ dùng [Piper](../../take.py) dự phòng nếu một giọng đáp ứng brief.
- Chỉ `--enroll` khi xác minh nguồn, người nói đồng ý và có quyền sao giọng đúng phạm vi. Giấy phép dữ liệu mở hoặc quyền phát preset chưa đủ xác nhận đồng ý sao giọng. Dùng một đoạn liền 5–8 giây, ít ồn, không cắt chữ. Nghe mẫu gốc và hai câu mới. Chỉ thêm `--no-denoise` khi đã nghe và xác nhận bản sạch. Kiểm `conditioning` trong hồ sơ riêng ở `runs/local-acting/private-voices`. Không giao mẫu, vector hoặc hồ sơ. Nêu đúng ngôn ngữ đầu vào và đầu ra.

## Thu và duyệt

1. Tạo `lines.json` theo [mẫu](../../VieNeu.md). TTS đọc `text` ở speed 1, không dùng style. Từ điển áp dụng lần lượt `--dict`, `phoneme_dict.json`, `phoneme_dict` của câu. So phonemes, rồi nghe phát âm. Dùng `caption` nếu chữ cần khác lời đọc. Không đưa tag diễn xuất vào phụ đề.
2. Trong câu thoại, `[cười]`, `[thở dài]` và `[hắng giọng]` mặc định tách lời rồi ghép mẫu CC0 đã kiểm hash. Dùng `cueBank` là `auto`, `low` hoặc `high`. Nghe độ hợp giọng và hai phía của mối nối. Đây là tiếng ghép từ người khác. Nếu cần chính giọng nhân vật, dùng bản thu đã xác minh. Chỉ dùng `cueMode: native` để thử đối chứng. Không chèn thêm cùng tiếng ở `reactions`.
3. Dùng `slot` hoặc `maxSeconds` khi có giới hạn thật. Chạy [local_voice.py](../../local_voice.py) với `--align` khi cần cue miệng. Công cụ lưu WAV thô và WAV mono PCM16 48 kHz đã trim, cân LUFS, giới hạn đỉnh, co giữ cao độ nếu cần trước khi căn miệng. Nếu cần vượt 1,15× thì rút lời hoặc đổi giọng. Không cắt đuôi để lấp slot.
4. Sau khi [cài ASR](../../VieNeu.md#asr), thêm `--asr-model viet-asr --suggest-retry` khi cần so lời. Chọn `viet-asr+pho` nếu chấp nhận chậm hơn để giảm báo nhầm. Kiểm `preflight.transcribedIds`, `retryCandidates`, từng `checks.asr`, `flags` và `composition`. Ưu tiên nghe đầu câu khi có HOT_START hoặc EARLY_ONSET kể cả khi máy chép đúng. Kiểm lại mọi take, cả câu không cờ. Không suy duyệt từ ASR. Trước preview dùng `--retry id1 id2`, nghe và cập nhật `listening.json` theo hash thực. Sau preview lập revision mới.

## Dựng và kiểm

- Dùng `sound.score` theo [hướng dẫn](../../VieNeu.md) để đưa nguồn đã xác minh, phiếu nghe và các tệp sáng tác đã khai vào `settings.json`. Nhịp mặc định cách 250 ms. Đặt `at`, `slot` hoặc `gap`. Chỉ cho chen lời bằng gap âm hoặc `allowOverlap: true`. Kiểm hai câu vẫn nghe được.
- Với giọng mono, chỉ thêm stem cần thiết. `music` được hạ dưới lời. `fx` là hiệu ứng. `reactions` đặt tiếng cười, thở hoặc phản ứng tổng hợp có nguồn vào `at` hoặc sau một câu. Bỏ hết các tùy chọn trên cho bản chỉ lời. Khi brief không có tiếng, bỏ cả bước làm tiếng. Nguồn stereo dùng đường stereo và kiểm cả hai kênh.
- Chọn SRT rời, chữ gắn hình bằng `typeset` hoặc tắt chữ. So từng dòng `vi.srt`, ngắt câu dài và vị trí hai dòng chồng trên master. Với nhân vật nhìn thấy miệng, dùng `sound.rhubarb` và atlas chín hình A–H/X ở vị trí cố định. Kiểm từng vùng qua MP4. Giữ `mouthPixel` và RMS cho các job cũ. Không suy diễn đạt âm vị từ việc khớp hình.
- Đầu ra gồm WAV, log, cue, stem, mix và phụ đề được yêu cầu. Nghe toàn bộ master, đo sync, đỉnh, LUFS và độ rõ dưới nhạc. Không dùng số đo thay nhận xét nghe nhìn. Khi thu lại phải tính lại cue, miệng, phụ đề, mix và QA.
- Nếu cần xem ngay trong VS Code, dùng Python video chạy `v2/audio_preview.py <master.mp4>` từ gốc repo. Gửi đường dẫn bản MP3 riêng trong `runs/` cùng master H.264 + AAC 48 kHz. Vẫn nghe và QA đúng master.
