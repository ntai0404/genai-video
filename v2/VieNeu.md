# Lồng tiếng Việt trên CPU · V0.2.1

Dùng cho lời mới được phép sáng tạo. Khi brief cần bản thu xác định, giữ nguyên bản thu theo [hợp đồng nguồn](README.md#sources). Khi máy có đủ môi trường, mặc định chọn VieNeu v3 Turbo. Nếu thiếu và một giọng đã đủ, có thể dùng [Piper](../studies/01/voice/README.md) qua [take.py](take.py) ở thư mục mới. Đừng đổi giọng đã được yêu cầu, gộp nhiều vai hoặc thay giọng thật bằng TTS.

## Cài đặt một lần

Đã kiểm trên Windows x64 với Python 3.11.9, PowerShell, CPU ONNX và FP32. Mở PowerShell tại gốc project. Dùng Python đã xác minh. Các lệnh cài dành cho thư mục mới. Khi đã cài, chạy kiểm tra từ bước `--fetch` hoặc `--list`. Kiểm mã thoát sau từng lệnh, dừng nếu khác 0. Chỉ cài đặt và tải model cần Internet.

```powershell
$repo = (Get-Location).Path
$root = Join-Path $repo 'runs/local-acting'
$lib = Join-Path $root 'lib'
$tts = Join-Path $root 'tts/Scripts/python.exe'
$tool = Join-Path $repo 'v2/local_voice.py'
$env:PYTHONUTF8 = '1'
python -m venv "$root/tts"
& $tts -m pip install --only-binary=:all: --no-compile --target $lib -r "$repo/v2/voice-requirements.txt"
& $tts -m pip install --only-binary=:all: --no-deps --no-compile --target $lib vieneu==3.8.7
& $tts -B $tool --fetch
$env:HF_HUB_OFFLINE = '1'
& $tts -B $tool --list
```

- [SDK 3.8.7](https://pypi.org/project/vieneu/3.8.7/), wheel SHA-256 `bc117105dc0206fa61132a777def858c917044c830509e17c80123c76dbf36e2`. `--no-deps` áp dụng riêng cho SDK sau khi đã cài [các phụ thuộc cho đường CPU](voice-requirements.txt). Không cần PyTorch hoặc GPU. CLI thêm lib vào đường dẫn Python. Dùng môi trường video của [README](../README.md) cho score, studio và FFmpeg.
- [voice-lock.json](voice-lock.json) chứa repo, revision, đường dẫn, byte và SHA-256 cho 20 tệp, tổng 636.971.419 byte. [v3 Turbo b5daee79](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo/tree/b5daee790bf7f94da74232259b4d8388dd2b80a7) gồm speaker_encoder.onnx và denoiser.onnx. MOSS là codec âm thanh của đường này. `--fetch` dùng curl.exe qua HTTPS, kiểm rồi mới nhận file thiếu vào `runs/local-acting/cache/hub`. Nếu sai hash hoặc refs/main, kiểm tra đúng cache và sửa tệp lỗi trước khi tiếp tục. CLI không tự ghi đè tệp hỏng. Cache cũ thiếu hai model bổ sung vẫn cho thu preset. Enroll cần cả hai.
- Chạy lại từ cache hoàn toàn local. Không đưa câu thoại, audio tham chiếu, mã giọng hoặc nội dung riêng lên dịch vụ. CLI kiểm ngân hàng giọng gốc của SDK, ép offline và kiểm CPUExecutionProvider, 48 kHz. Mỗi WAV đã thu là đầu vào được pin, sinh lại có thể khác dù cùng tham số. Phát lại gói đã bàn giao không cần cài model.
- Tùy chọn Rhubarb cho `--align`. Tải và giải nén nguyên thư mục, giữ cả tài nguyên đi kèm. Bỏ qua khi đã có bản đúng.

```powershell
$pkg = 'Rhubarb-Lip-Sync-1.14.0-Windows'
$zip = Join-Path $root "$pkg.zip"
curl.exe -fSL "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/$pkg.zip" -o $zip
if ((Get-FileHash -Algorithm SHA256 $zip).Hash -ne '62fa416a8d5e382a3828ee4bef358ce520d0b4cabdeaea75a7ac266d098d1fe3') { throw 'Rhubarb zip' }
Expand-Archive -LiteralPath $zip -DestinationPath $root
if ((Get-FileHash "$root/$pkg/rhubarb.exe").Hash -ne '9e289c6b5939ef6b306a61e8105ec721fd8d52b3ce950d08891ea3cc7df5718d') { throw 'Rhubarb exe' }
```

## Thu và nghe duyệt

Tạo thư mục mới trong `runs/v2/` theo [AGENTS](../AGENTS.md). Từ đây chạy lệnh tại thư mục job với các biến PowerShell ở trên. Xem [bảng chọn vai](../studies/voice-casting/README.md) và [casting.json](../studies/voice-casting/casting.json). Tên giọng cần đúng dấu. Dấu † trong bảng là cảnh báo cần nghe kỹ từng chữ. `--list` trả tên dùng được trực tiếp trên stdout. Khi thu, các cảnh báo được gửi ra stderr và lưu trong từng take.

Tệp `lines.json` là một mảng UTF-8 không BOM. Ví dụ dưới đây dùng hai preset. Thời điểm `at` tính bằng giây chỉ là dự kiến. Khi dựng, có thể cấp thời điểm trong bộ nhớ của score.py sau khi đo take. Giữ nguyên tệp đã thu để đối chiếu hash.

```json
[
  {"id":"ask","at":0.4,"voice":"Quỳnh Anh","text":"Một pixel có màu gì?",
   "speed":1,"temperature":0.78,"top_k":25,"top_p":0.95,"repetition_penalty":1.2,"babble_retries":2},
  {"id":"answer","at":3.5,"voice":"Quốc Tuấn","text":"Nhìn xem, đó là một điểm ảnh màu vàng!"}
]
```

Nếu cần, tạo `phoneme_dict.json` cạnh `lines.json`, ví dụ `{"pixel":"pˈiɜc sˈɛw","YouTube":"juː t̪ˈuɜp"}`. Mỗi giá trị là chuỗi âm vị cho SDK. Từ điển chung truyền qua `--dict đường-dẫn.json`, sau đó từ điển job, cuối cùng là đối tượng `phoneme_dict` trong từng câu. Cấp sau ghi đè cấp trước. SDK khớp từ hoặc cụm từ sau chuẩn hóa, ví dụ YouTube thành you tube. Tránh khóa trùng sau chuẩn hóa. Kiểm `phonemes` và `dictionaryChanged` trong log rồi nghe A/B. Đây là chỉ báo thay đổi âm vị, phát âm đúng cần kiểm riêng. Dùng từ điển dành cho job vì bảng đang áp dụng được ghi trong log.

```powershell
& $tts -B $tool
# Thay lệnh trên bằng lệnh sau nếu cần cả từ điển chung và timing
# & $tts -B $tool --dict "$repo/runs/local-acting/common.json" --align
# Sau khi nghe, chỉ khi cần thu lại
& $tts -B $tool --retry ask
# Nhiều câu trong một lần
# & $tts -B $tool --retry ask answer
```

- Mặc định `temperature=0.8`, `top_k=25`, `top_p=0.95`, `repetition_penalty=1.2`, `babble_retries=2`. Tương ứng nhiệt độ ≥ 0, k nguyên 0–1024, p trong (0,1], hệ số lặp > 0 và số lần thử lại nguyên ≥ 0. Tùy chọn cuối điều khiển bộ phát hiện nói thêm của SDK cho đoạn rất ngắn. Nó không sửa được mọi lỗi hụt âm. Không dùng `style`, giữ speed 1. Thử nghiệm tag [cười], [thở dài], [hắng giọng] còn phụ thuộc từng lần thu. Duyệt tiếng thật trước khi chọn. Khi text chứa chỉ dẫn, soạn phụ đề tương ứng, không tự đưa chỉ dẫn kỹ thuật lên màn hình.
- Lần đầu tạo một WAV mono PCM16 48 kHz mỗi ID, đỉnh 24.000 và `voice.json`. Dùng ID ASCII bắt đầu bằng chữ, tối đa 63 ký tự gồm chữ, số, gạch ngang hay gạch dưới. Đừng dùng tên hệ thống, music, speech, bgm, sfx, mix hoặc ID chỉ khác nhau về hoa thường. Kiểm âm đầu, cuối, ngắt, số, tên riêng và diễn xuất từng vai. Chia lời quá dài thành nhiều câu nếu nhịp hoặc phát âm chưa đạt.
- Trước preview, thu lại với cùng `--dict` nếu ban đầu có dùng. Được sửa câu, giọng và thông số của ID thu lại. Khi đổi từ điển, chọn tất cả ID có chuỗi âm vị thay đổi. Câu không đổi âm vị giữ nguyên WAV và thông tin của lần thu gốc. Danh sách ID phải giữ nguyên. Bản thu đang dùng có một dòng log mỗi ID. `calls` và `elapsed` thuộc lệnh gần nhất. `.voice-history/` giữ log cũ cùng WAV và timing đã thay, ngoài gói giao. Sau khi thu lại, nghe lại, tính cue từ số sample, chạy lại score và QA. Không khôi phục duyệt từ phiên trước.
- `--align` tạo `<id>.mouth.json` với hash WAV và cue Rhubarb phonetic. Khi retry một câu đã căn miệng, tự căn lại kể cả khi bỏ cờ. Cue chỉ là hình miệng gợi ý. Khi cần lip-sync, tự đối chiếu hình với âm, không suy ra đã đạt mức âm vị. Sau preview chuyển sang revision mới theo [quy trình](../AGENTS.md). Khi cần dùng lại take, sao chép bộ `lines.json`, từ điển, WAV, timing và `voice.json` cùng lịch sử sang vùng làm việc mới trước khi retry. Nếu tiến trình bị ngắt đột ngột, kiểm tra tiến trình, hash và bản lưu trước khi xử lý khóa `.voice-busy`.
- [sound.mix](sound.py) kiểm log mới trước khi ghi stem, nạp time qua `at`, không đổi tốc độ. Tạo nguồn cho từng đầu vào và kiểm lại metadata sau mix. Dùng đường riêng chỉ giọng khi không có nhạc hoặc SFX theo AGENTS. Duyệt preview, rồi render, QA, nghe master, review, gate và deliver nội bộ.

## Thư viện giọng riêng

Chỉ dùng mẫu đã xác minh cho đúng người nói, đúng phạm vi và có quyền sao giọng. Không suy ra đồng ý từ việc có file hay giấy phép phát lại. Clip rõ, một giọng, không nhạc, dài tối đa 8 giây, mono hoặc stereo, ưu tiên WAV. Lưu mẫu và metadata ngoài job bàn giao. Kiểm hash bằng `Get-FileHash -Algorithm SHA256`. Tài liệu JSON cần tất cả trường dưới đây.

| Trường | Điều kiện |
|---|---|
| source, entity, edition, publisher, acquiredAt | Nguồn, đối tượng, phiên bản, chủ thể cung cấp, thời điểm ISO 8601 có múi giờ. Không dùng URL có khóa. |
| sha256, kind, channel, origin | Hash hex thường của đúng audio, kind là audio. Đặt channel và origin theo [hợp đồng nguồn](README.md#sources). |
| verdict, evidenceLevel, scope, license | Sau khi xác minh nguồn mới ghi PASS và VERIFIED. scope là mảng chứa internal, giấy phép chưa rõ ghi UNKNOWN. |
| allowed, rightsEvidence | Mảng có cả voice-cloning và synthesis cùng mô tả căn cứ thực, có thể tra lại. |
| consent | Đối tượng có confirmed là true, scope là internal, basis là speaker-permission cho người nói đã đồng ý. Chỉ dùng synthetic-test cho thử nghiệm tổng hợp tự tạo local hoặc session có căn cứ. |
| expires | Nếu có hạn, dùng mốc ISO 8601 có múi giờ. Hồ sơ hết hạn bị từ chối khi nạp. |

```powershell
& $tts -B $tool --enroll 'Vai A' --reference "$root/references/a.wav" --source "$root/references/a.json"
& $tts -B $tool --list
```

Trong `lines.json` đặt `"voice":"Vai A"`. Bộ lưu riêng [voice_profiles.py](voice_profiles.py) giữ vector, mã âm thanh, thời điểm, checksum và metadata trong `runs/local-acting/private-voices/`. Không sửa `lib/vieneu/assets/voices_v3_turbo.json`. Mỗi tên chỉ enroll một lần. Giữ hồ sơ riêng tư như dữ liệu giọng nói, giới hạn truy cập trên máy và không đưa vào Git, log công khai hay gói video. CLI kiểm khai báo và hash, người vận hành phải đối chiếu căn cứ thật. Dừng dùng khi rút đồng ý. Gói nội bộ không tự cho phép công bố.

Kiểm hợp đồng từ gốc repo bằng `python -B v2/test_local_voice.py -v` với Python video. Các test này chạy không cần trọng số. Muốn kết luận về chất lượng giọng phải nghe thêm WAV thật và MP4.
