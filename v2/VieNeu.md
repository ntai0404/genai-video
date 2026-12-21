# Lồng tiếng Việt trên CPU · V0.2.1

Dùng cho lời mới được phép sáng tạo. Khi brief cần bản thu xác định, giữ nguyên bản thu theo [hợp đồng nguồn](README.md#sources). Khi máy có đủ môi trường, mặc định chọn VieNeu v3 Turbo. Nếu thiếu và một giọng đã đủ, có thể dùng [Piper](../studies/01/voice/README.md) qua [take.py](take.py) ở thư mục mới. Đừng đổi giọng đã được yêu cầu, gộp nhiều vai hoặc thay giọng thật bằng TTS.

## Cài đặt một lần

Đã kiểm trên Windows x64 với Python 3.11.9, PowerShell, CPU ONNX và FP32. Đặt FFmpeg và ffprobe trên PATH. Cần bộ lọc `loudnorm` cho mọi take. Với cửa sổ thời gian chặt, ưu tiên `rubberband`, dự phòng `atempo`. Kiểm bằng `ffmpeg -hide_banner -filters | Select-String "loudnorm|rubberband|atempo|whisper"`. Không cần bộ lọc `whisper` khi bỏ đối chiếu ASR. Mở PowerShell tại gốc project. Dùng Python đã xác minh. Các lệnh cài dành cho thư mục mới. Khi đã cài, chạy kiểm tra từ bước `--fetch` hoặc `--list`. Kiểm mã thoát sau từng lệnh, dừng nếu khác 0. Chỉ cài đặt và tải model cần Internet.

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

Tệp `lines.json` là một mảng UTF-8 không BOM. Ví dụ dưới đây dùng hai preset. Thời điểm `at` tính bằng giây từ đầu hình. Khi bỏ `at`, bộ trộn tự xếp theo số mẫu sau hậu kỳ. Giữ nguyên tệp đã thu để đối chiếu hash.

```json
[
  {"id":"ask","at":0.4,"voice":"Quỳnh Anh","text":"Một pixel có màu gì?","caption":"1 pixel có màu gì?",
   "speed":1,"temperature":0.78,"top_k":25,"top_p":0.95,"repetition_penalty":1.2,"babble_retries":2},
  {"id":"answer","gap":0.25,"voice":"Quốc Tuấn","text":"Nhìn xem, đó là một điểm ảnh màu vàng!"}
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
- Lần đầu tạo `<id>.raw.wav` với đỉnh 24.000, `<id>.wav` đã hậu kỳ và `voice.json`. Cả hai tệp là mono PCM16 48 kHz. Dùng ID ASCII bắt đầu bằng chữ, tối đa 63 ký tự gồm chữ, số, gạch ngang hay gạch dưới. Đừng dùng tên hệ thống, music, speech, bgm, sfx, mix, reactions hoặc ID chỉ khác nhau về hoa thường. Kiểm âm đầu, cuối, ngắt, số, tên riêng và diễn xuất từng vai. Chia lời quá dài thành nhiều câu nếu nhịp hoặc phát âm chưa đạt.
- Trước preview, thu lại với cùng `--dict` nếu ban đầu có dùng. Được sửa câu, giọng và thông số của ID thu lại. Khi đổi từ điển, chọn tất cả ID có chuỗi âm vị thay đổi. Câu không đổi âm vị giữ nguyên WAV và thông tin của lần thu gốc. Danh sách ID phải giữ nguyên. Bản thu đang dùng có một dòng log mỗi ID. `calls` và `elapsed` thuộc lệnh gần nhất. `.voice-history/` giữ log cũ cùng WAV và timing đã thay, ngoài gói giao. Nếu đổi giới hạn thời lượng, chọn lại ID đó. Sau khi thu lại, nghe lại, cập nhật phiếu nghe theo hash mới, chạy lại score và QA. Không khôi phục duyệt từ phiên trước.
- `--align` tạo `<id>.mouth.json` với hash WAV và cue Rhubarb phonetic. Khi retry một câu đã căn miệng, tự căn lại kể cả khi bỏ cờ. Cue chỉ là hình miệng gợi ý. Khi cần lip-sync, tự đối chiếu hình với âm, không suy ra đã đạt mức âm vị. Sau preview chuyển sang revision mới theo [quy trình](../AGENTS.md). Khi cần dùng lại take, sao chép bộ `lines.json`, từ điển, WAV, timing và `voice.json` cùng lịch sử sang vùng làm việc mới trước khi retry. Nếu tiến trình bị ngắt đột ngột, kiểm tra tiến trình, hash và bản lưu trước khi xử lý khóa `.voice-busy`.

## Hậu kỳ và kiểm tra từng câu

[mastering.py](mastering.py) chạy ngay sau khi SDK trả PCM, trước khi tạo cue miệng. `speed` của TTS luôn là 1. Mỗi mục trong `voice.json.takes` ghi lại các số đo sau.

| Trường | Cách đọc |
|---|---|
| `raw`, `sha256`, `after` | Đường dẫn và SHA-256 tệp thô, SHA-256 WAV cuối, số mẫu, giây, LUFS tích hợp, true peak dBTP và RMS dBFS trước và sau. Mỗi phép đo cuối đọc tín hiệu sau lượng tử hóa. |
| `trim`, `trimmedSamples` | Số mẫu bỏ hoặc thêm ở đầu và đuôi, trước khi co thời gian. Chia số mẫu cho 48 để ra ms. Giữ khoảng 45 ms hai bên mẫu vượt 4 đơn vị PCM16, bù đệm thiếu và fade 4 ms ở biên. Giữ khoảng nghỉ nội câu. Nếu đầu vào đã cụt, thêm đệm không khôi phục được chữ. |
| `mastering` | Lọc thông cao nhẹ 75 Hz. Nhắm −20 LUFS từng câu, dùng RMS −20 dBFS nếu quá ngắn để đo LUFS. Giới hạn đỉnh với tín hiệu lấy mẫu gấp bốn và đo lại WAV cuối bằng FFmpeg, trần −2 dBTP. Đọc gain và mức giảm đỉnh thực tế. |
| `timeStretch`, `tempoFilter`, `maxSamples` | 1 là giữ nguyên. Chỉ tăng nhịp nếu tràn, tối đa 1,15×. Rubber Band giữ cao độ, formant và chọn chuyển tiếp mượt. Nếu bộ lọc không khả dụng hoặc trả sai độ dài, thử atempo trong cùng giới hạn. Không cắt phần dư. |
| `checks`, `flags` | Độ dài vùng có tiếng, ước lượng nhịp theo đơn vị từ, mức 10 ms đầu và cuối WAV thô, khoảng ngắt lớn nhất. Thông báo ra stderr ngay sau mỗi câu. |

- `FAST_OR_MISSING_WORDS` trên 7 và `SLOW_OR_EXTRA_WORDS` dưới 2 đơn vị/giây là dấu hiệu cần nghe, không đủ xác định thiếu hoặc thêm chữ. Cách đếm tiếng gần đúng theo từ, kém chính xác với tiếng Anh, số và chữ viết tắt. `LONG_PAUSE` khi ngắt từ 750 ms. `HOT_START` và `HOT_END` khi 10 ms biên lớn hơn −38 dBFS. `LOUDNESS_OFFSET` khi lệch mục tiêu hơn 1 LU.
- Chỉ khi đã có trọng số Whisper đa ngôn ngữ dạng whisper.cpp `.bin` và bộ lọc tương ứng, thêm `--asr-model "đường-dẫn-model.bin"`. FFmpeg chạy CPU, tiếng Việt, không tải gì. Đọc `checks.asr` gồm bản chép lời, hash model và độ giống theo chuỗi từ. Dưới 0,8 ghi `ASR_MISMATCH`. Nếu cờ đã bật nhưng không chạy được, lệnh báo lỗi. Không yêu cầu cài model cho quy trình thường.
- Nghe cả đầu câu, đuôi câu và khoảng chuyển. So trực tiếp với bản thô khi có cảnh báo. Không đổi cảnh báo thành kết luận tự động. Khi lỗi, dùng `--retry` trước preview hoặc revision mới về sau.

## Đặt lời vào hình và làm phụ đề

- Các mốc trong `lines.json` tính bằng giây. Khi không có mốc, bắt đầu từ 0 rồi cách cuối vùng thoại trước 0,25 giây. Dùng `"gap":0.4` để nghỉ 400 ms hoặc `"gap":-0.35` để chen 350 ms. Với `"at":5.2` hay `"slot":[8.25,10]`, chồng lời cần `"allowOverlap":true`. Không trộn gap với mốc tuyệt đối trong cùng một câu. Hai vai có thể nói cùng lúc, một miệng chỉ thuộc một lượt ở mỗi thời điểm.
- `slot` đặt điểm bắt đầu và giới hạn cuối, `maxSeconds` chỉ giới hạn độ dài. Khi có cả hai thì chọn mức ngắn hơn. Câu ngắn giữ nguyên, không kéo dài để lấp khung. Câu quá dài sẽ báo số giây dư để rút lời hoặc đổi giọng. Khóa hash bản hình và xác định frame mục tiêu trước khi thu. Xem lại khoảnh khắc hành động trên master.
- `text` đi vào TTS. `caption` chỉ hiển thị. Nếu bỏ trống, phụ đề lấy từ text đã gỡ chỉ dẫn diễn xuất. Nếu tự đưa tag vào caption, công cụ chặn. [dialogue.py](dialogue.py) chia câu dài ở ranh giới từ, ưu tiên dấu câu rồi tìm vùng năng lượng thấp quanh thời điểm dự kiến trên WAV. Mặc định 52 ký tự, tùy chỉnh bằng `captionMaxChars` từ 8. Mỗi phần cần ít nhất 450 ms. Đây là ước lượng, không xác định ranh giới từ bằng nhận dạng. Hai vai đang nói cùng lúc sẽ hiện thành hai dòng trong cùng khoảng SRT và trên hình.
- Khi lời đã duyệt, tạo `listening.json` với `voiceLog` là SHA-256 của `voice.json` và `takes` là đối tượng có khóa bằng từng ID. Mỗi mục cần `sha256` của WAV cuối, `verdict` (PASS, FAIL hoặc BLOCKED), `evidenceLevel` và `finding` cụ thể. Dùng `Get-FileHash -Algorithm SHA256` và chuyển mã hex về chữ thường. Chỉ dùng PASS + VERIFIED sau khi nghe, không tự sinh nhận xét từ log. Thay WAV hoặc thu lại làm phiếu cũ mất hiệu lực.

## Tạo score.py

Ví dụ dưới đây dành cho job có lời sáng tác, hình từ `scene.py`, `plan.json` theo [AGENTS](../AGENTS.md) và SRT rời. Chỉ liệt kê vào `authored` những tệp thực sự do phiên này tạo. Nếu là tài liệu nhập, dùng metadata gốc tại `plan["rights"]`, khai đúng `visual` hoặc `additional` và bỏ tệp đó khỏi `authored`.

```python
from contracts import read
from sound import score

plan = read("plan.json")
authored = {f: "support" for f in (
    "plan.json", "scene.py", "score.py", "lines.json", "listening.json"
)}
score(plan, creator="Tổ dựng nội bộ", authored=authored, captions="sidecar")
```

Chạy tại thư mục job bằng Python video, với `$env:PYTHONPATH = Join-Path $repo 'v2'`. `score` đọc `lines.json`, kiểm hash `voice.json`, phiếu nghe, WAV thô, WAV đã duyệt, timing và từ điển. Nếu có `phoneme_dict.json`, khai nguồn như các tệp đầu vào khác. Helper tạo `settings.json`, cue theo mẫu, `rights` cho đầu ra đã biết và `shotAssets` theo phần giao với mỗi shot. Giữ nguyên nguồn nhập đã xác minh. Với bản thân từng shot có hình riêng, khai `shotAssets` phần hình trong plan. Kiểm lại từng ràng buộc `required` và `grounding` theo brief. Helper không cấp quyền công bố.

- Khi chỉ cần giọng, helper tạo `speech.wav` và `mix.wav`, không tạo stem câm. Thêm `music=` và/hoặc `fx=` là mảng float mono 48 kHz bằng độ dài phim. Khi có nhạc, hạ về 37% dưới lời với dốc 200 ms. Các cue chồng được cộng tuyến tính rồi hạ gain chung khi cần để giữ khoảng trống cho đỉnh. Đọc `audio.dialogue` để xem gain và số mẫu chồng. QA dựng lại phép cộng và so với stem, mix và AAC.
- Để chèn phản ứng, dùng WAV mono 48 kHz có hash và provenance. Thêm, chẳng hạn, `reactions=[dict(id="reo",path="wow.wav",after="answer",delay=0.12,gain=0.7)]`. Có thể thay `after` và `delay` bằng `at=6.5`. Khai `authored["wow.wav"]="audio"` chỉ khi tự tạo. Bản thu thật cần nguồn đã kiểm và phép mix theo hợp đồng. Kiểm tràn thời gian và nghe lại. Dùng stem `reactions.wav` khi có cue.
- Với `captions="burned"` (mặc định), `scene.py` phải gọi `sound.typeset(im,t,x["cues"])` sau khi ghép hình. Mẫu này dùng Arial Bold trên Windows. Với `"sidecar"` không cần font. Với `False` bỏ phụ đề. Luồng mức thấp `sound.mix(x,lines,music,fx,marks,notes)` vẫn nhận dạng gọi cũ, hỗ trợ bỏ nhạc và hiệu ứng. Khi dùng riêng `mix`, người dựng tự khai đủ nguồn và shot.

## Ghép miệng theo Rhubarb

Chỉ dùng khi có nhân vật đang nói trên hình. Khai `"mouth":"may"` ở từng câu cần ghép và chạy `--align`. Với bản minh họa có mặt ở vị trí cố định, đặt trong `plan.json` một mục như `"mouthTracks":{"may":{"atlas":"may.png","box":[288,241,84,56]}}`. Khai nguồn ảnh. Mỗi dải PNG RGB có chín ô liên tiếp đúng thứ tự `ABCDEFGHX`, mỗi ô bằng kích thước vùng miệng thật, kể cả nền. Ví dụ này cần ảnh 756×56. Dùng hình phân biệt được khi mã hóa, X là trạng thái nghỉ.

```python
from contracts import read
from sound import rhubarb, mouth_sprites, typeset

x = read("settings.json")
tracks = x["mouthTracks"]
pose = rhubarb(x["cues"], tracks)
bank = {role: mouth_sprites(tr) for role, tr in tracks.items()}

def composite(im, t):
    for role, tr in tracks.items():
        im.paste(bank[role][pose(role, t)], tr["box"][:2])
    return typeset(im, t, x["cues"])  # khi gắn chữ trực tiếp
```

Trong `scene.frame`, truyền hình hiện tại và giây từ đầu phim cho `composite`. Helper trừ vị trí mẫu của từng câu, chọn cue đang hiệu lực và trả X khi nghỉ. QA kiểm hash WAV và JSON, sau đó so vùng miệng giải mã ở **từng frame** với cả chín ảnh. Hình không phân biệt được, sai tư thế, thiếu chuyển động hoặc không khớp nguồn sẽ chặn. Cách này áp dụng cho vùng cố định, không tự theo dõi mặt chuyển vị và không chứng nhận phát âm cấp âm vị. Job cũ dùng `mouth: true` vẫn theo RMS và `mouthPixel`.

Sau khi tính score, duyệt preview, render, QA, nghe và xem master, review, gate rồi deliver nội bộ theo [quy trình](../AGENTS.md).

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

Kiểm hợp đồng từ gốc repo bằng `python -B v2/test_local_voice.py -v` và `python -B v2/test_dialogue.py -v` với Python video cùng FFmpeg. Các test này chạy không cần trọng số. Muốn kết luận về chất lượng giọng phải nghe thêm WAV thật và MP4.
