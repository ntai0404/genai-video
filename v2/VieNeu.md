# Lồng tiếng đa ngôn ngữ · V0.2.1

Dùng cho lời mới được phép sáng tạo. Khi brief cần bản thu xác định, giữ nguyên bản thu theo [hợp đồng nguồn](README.md#sources). Với lời Việt mới, mặc định chọn VieNeu v3 Turbo trên CPU. Nếu thiếu và một giọng đã đủ, có thể dùng [Piper](../studies/01/voice/README.md) qua [take.py](take.py) ở thư mục mới. Đừng đổi giọng đã được yêu cầu, gộp nhiều vai hoặc thay giọng thật bằng TTS.

<a id="routing"></a>
## Chọn đường cho từng câu

| Tầng | Ngôn ngữ | `engine` và giọng khởi đầu | Cách chạy đã kiểm tại máy |
| --- | --- | --- | --- |
| Thuyết minh nhanh | VI | `vieneu` · Quỳnh Anh, Mai Anh | SDK 3.8.7, ONNX CPU, INT8 khi đủ bộ, FP32 dự phòng hoặc đối chứng |
| Thuyết minh nhanh | EN | `kokoro` · af_heart, af_nicole, af_sky, af_bella, am_michael, bf_emma | Kokoro-82M v1.0 FP32, eSpeak NG và ONNX CPU |
| Thuyết minh nhanh | ES | `kokoro` · ef_dora | Cùng phiên Kokoro, phát âm tiếng Tây Ban Nha |
| Diễn xuất chọn lọc | EN trước, rồi thử ngôn ngữ khác | `qwen3` · Ryan | CustomVoice 1.7B Q8_0, audio.cpp CPU, điều khiển bằng `instruct` |
| Diễn xuất chọn lọc | VI | `voxcpm2` · design hoặc vi-neutral | BaseLM Q8_0 CPU và Acoustic F16 qua Vulkan, đã chạy với Iris Xe |

Ví dụ cho `lines.json` dưới đây minh họa nhiều vai. Có thể bỏ những dòng không cần. Chỉ dùng các engine đã chuẩn bị. Tên và ngôn ngữ của từng vai phải khớp. `--list` liệt kê riêng VieNeu. Bỏ `engine` vẫn dùng VieNeu, kể cả khi câu có tiếng Anh. Giữ cùng bộ giọng trong một vai trừ khi đã nghe và duyệt thay đổi.

```json
[
  {"id":"ask","voice":"Quỳnh Anh","text":"[cười nhẹ] Mình đi thôi!","cueMatch":"praat"},
  {"id":"en","engine":"kokoro","language":"en","voice":"af_heart","text":"To go, please."},
  {"id":"es","engine":"kokoro","language":"es","voice":"ef_dora","text":"Para llevar, por favor."},
  {"id":"stop","engine":"qwen3","language":"en","voice":"Ryan","text":"Wait! Don't open that door!","instruct":"Urgent, sharp attack on the first word."},
  {"id":"warn","engine":"voxcpm2","language":"vi","voice":"vi-neutral","text":"Khoan đã! Vẫn còn người ở trong đó!","instruct":"女性，焦急，大声警告，语速稍快"}
]
```

- Mọi engine đi qua cùng bước kiểm tín hiệu, lưu WAV thô, mastering, kiểm tra trước khi nghe, căn miệng tùy chọn và `sound.score`. Tệp đích đều mono PCM16 48 kHz. Kokoro và Qwen3 dùng lọc đa pha từ 24 lên 48 kHz. Phép đổi này không phục hồi dải tần đã mất.
- Đọc `voice.json` theo `takes[].engine`, `precision`, `language`, `version`, `source`, `settings`, `raw`, `sha256` và `flags`. Xem `engines` để biết độ chính xác từng đường khi giá trị chung là `mixed`. Các lượt thu lại giữ nguyên thông tin của câu không đổi. Từ điển và thông số lấy mẫu của VieNeu chỉ áp dụng cho VieNeu. Đối chiếu ASR Việt chỉ chạy trên câu VI.
- Kokoro nhận 2–509 âm vị mỗi đoạn. Chọn `bf_emma` cho giọng Anh, các giọng `af_` và `am_` cho giọng Mỹ. Với ES dùng `ef_dora`. Tách câu dài. Nếu phát âm tên riêng chưa đúng, điều chỉnh lời đọc, giữ chữ chính xác ở `caption` và nghe lại.
- Câu diễn xuất cần `instruct` ngắn và một dòng lời. Ưu tiên 1–2 câu ngắn, nghe lại phát âm, từ cuối, khoảng thở và độ đúng ý. Qwen3 cho phép mã en, es, fr, de, it, pt, ru, zh, ja, ko. Danh sách chấp nhận đầu vào không đảm bảo chất lượng từng ngôn ngữ. Thử EN trước. VoxCPM2 dùng `design` cho giọng do chỉ dẫn tạo hoặc `vi-neutral` với [mẫu neo tổng hợp](voice-anchors/vi-neutral.wav) cục bộ, nguồn trong [lock](acting-lock.json). Không nhận file giọng tùy ý. Neo không đảm bảo cùng diễn viên giữa các câu. Không tự thay ngữ điệu bằng ngân hàng mã tham chiếu.

### Kiểm lời ở câu cao trào

Trong ví dụ trên, chỉ dẫn cho VoxCPM2 có nghĩa là nữ, khẩn trương, cảnh báo lớn tiếng, hơi nhanh. Với chính câu “Khoan đã! Vẫn còn người ở trong đó!”, đã so bốn cách thu local cùng seed 387, năm bước khuếch tán và cùng bản GGUF. Chỉ dẫn tiếng Việt thử ở hai lượt đầu là “Nữ, lo lắng, gọi to để ngăn bạn lại.”. Cả ngôn ngữ lẫn cách diễn đạt chỉ dẫn đều thay đổi ở hai lượt sau.

| Giọng | Chỉ dẫn | Nghe và đối chiếu với VietASR |
| --- | --- | --- |
| `design` | Tiếng Việt | Thiếu “đó” cả ở WAV thô. Loại. |
| `vi-neutral` | Tiếng Việt | Có “đó”, âm đầu yếu, ASR chép thành “Hoàn”. Thu lại. |
| `design` | Theo ví dụ | Đủ đuôi câu, từ đầu nghe gần “khoảng”, có tiếng phụ trong khoảng nghỉ. Chưa chọn. |
| `vi-neutral` | Theo ví dụ | Nghe đủ lời, ASR khớp, chọn cho câu này. |

Đây là đối chiếu một câu. Chưa suy ra được chỉ dẫn bằng ngôn ngữ nào tốt hơn nói chung. Dùng `--asr-model viet-asr --suggest-retry` nếu đã cài. Nghe cả câu và so WAV thô với bản hậu kỳ. Khi mất chữ, sửa chỉ dẫn hoặc chọn lại giọng phù hợp rồi `--retry` đúng ID. Hai đường diễn xuất ghim seed nên chạy lại nguyên đầu vào có thể lặp lỗi. Duyệt lại màu giọng với những câu của cùng vai. Không tự đổi giọng sau khi đã khóa nhân vật.

## Cài đặt một lần

Đã kiểm trên Windows x64 với Python 3.11.9, PowerShell, ONNX CPU với INT8 và FP32. Đặt FFmpeg và ffprobe trên PATH. Cần bộ lọc `loudnorm` cho mọi take. Với cửa sổ thời gian chặt, ưu tiên `rubberband`, dự phòng `atempo`. Kiểm bằng `ffmpeg -hide_banner -filters | Select-String "loudnorm|rubberband|atempo|whisper"`. Không cần bộ lọc `whisper` khi bỏ đối chiếu ASR. Mở PowerShell tại gốc project. Dùng Python đã xác minh. Các lệnh cài dành cho thư mục mới. Khi đã cài, chạy kiểm tra từ bước `--fetch` hoặc `--list`. Kiểm mã thoát sau từng lệnh, dừng nếu khác 0. Thu local sau khi cài và tải model không cần Internet.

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
- [voice-lock.json](voice-lock.json) chứa repo, revision, đường dẫn, byte và SHA-256 cho 27 tệp, tổng 802.467.567 byte, gồm 7 tệp `onnx_int8` thêm 165.496.148 byte. [v3 Turbo b5daee79](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo/tree/b5daee790bf7f94da74232259b4d8388dd2b80a7) gồm speaker_encoder.onnx và denoiser.onnx. MOSS là codec âm thanh của đường này. `--fetch` dùng curl.exe qua HTTPS, kiểm rồi mới nhận file thiếu vào `runs/local-acting/cache/hub`. Nếu sai hash hoặc refs/main, kiểm tra đúng cache và sửa tệp lỗi trước khi tiếp tục. CLI không tự ghi đè tệp hỏng. Cache cũ thiếu hai model bổ sung vẫn cho thu preset. Enroll cần cả hai.
- Không chỉ định `--precision` sẽ dùng INT8 nếu có đủ bảy tệp, FP32 nếu thiếu. `--precision int8` yêu cầu đủ bộ và `--precision fp32` ép đối chứng. Sai hash ở bộ được chọn thì dừng. `--fetch` giữ tệp cũ hợp lệ và bổ sung phần thiếu của cả hai. Trên CPU khác hãy nghe thử INT8 và đối chiếu FP32 trước khi chọn.
- Mặc định chạy lại từ cache hoàn toàn local. Không đưa audio tham chiếu, mã giọng hoặc nội dung riêng lên dịch vụ. CLI kiểm ngân hàng giọng gốc của SDK, ép offline và kiểm CPUExecutionProvider, 48 kHz. Mỗi WAV đã thu là đầu vào được pin, sinh lại có thể khác dù cùng tham số. Phát lại gói đã bàn giao không cần cài model.
- Tùy chọn Rhubarb cho `--align`. Tải và giải nén nguyên thư mục, giữ cả tài nguyên đi kèm. Bỏ qua khi đã có bản đúng.

```powershell
$pkg = 'Rhubarb-Lip-Sync-1.14.0-Windows'
$zip = Join-Path $root "$pkg.zip"
curl.exe -fSL "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/$pkg.zip" -o $zip
if ((Get-FileHash -Algorithm SHA256 $zip).Hash -ne '62fa416a8d5e382a3828ee4bef358ce520d0b4cabdeaea75a7ac266d098d1fe3') { throw 'Rhubarb zip' }
Expand-Archive -LiteralPath $zip -DestinationPath $root
if ((Get-FileHash "$root/$pkg/rhubarb.exe").Hash -ne '9e289c6b5939ef6b306a61e8105ec721fd8d52b3ce950d08891ea3cc7df5718d') { throw 'Rhubarb exe' }
```

## Cài thêm khi cần

Đặt [các phụ thuộc chung](voice-requirements.txt) ở `$lib` như trên. Với máy chỉ thu Kokoro hoặc GGUF, không cần wheel VieNeu hoặc model của VieNeu. Các backend bổ sung dùng `runs/voice-runtime/`, không đọc thư mục khảo sát.

```powershell
$runtime = Join-Path $repo 'runs/voice-runtime'
& $tts -m pip install --only-binary=:all: --no-deps --no-compile --target "$runtime/lib" -r "$repo/v2/voice-extra-requirements.txt"
& $tts -B $tool --fetch kokoro
# Chỉ tải engine diễn xuất cần dùng
& $tts -B $tool --fetch qwen3
& $tts -B $tool --fetch voxcpm2
```

- [Lock Kokoro](kokoro-lock.json) ghim tokenizer, graph FP32 và bảy giọng. [Phụ thuộc bổ sung](voice-extra-requirements.txt) có phonemizer 3.4.0, espeakng-loader 0.2.4, praat-parselmouth 0.4.7 và psutil. Kiểm ONNX Runtime 1.23.2. Thư mục model có dạng `models/<engine>/<revision>/` dưới `$runtime`.
- [Lock diễn xuất](acting-lock.json) ghim từng GGUF, runtime, neo và checkpoint riêng của T4. `--fetch qwen3` kiểm hoặc tải GGUF cùng bản Windows x64 CPU của audio.cpp v0.9.9, chỉ giải nén tệp đã ghim. `--fetch voxcpm2` tải hai GGUF và **kiểm** bản dựng Vulkan tại `$runtime/bin/voxcpm2/voxcpm2-cli.exe`. Không có bản dựng phù hợp thì dừng. Các model và executable nằm ngoài Git. Trong một lệnh thu nhiều engine, CLI chạy từng câu GGUF trước khi mở phiên VieNeu và Kokoro. Sau khi tạo WAV thô mới nạp ASR nếu được yêu cầu, hậu kỳ và ghi log theo thứ tự kịch bản. Mỗi tiến trình GGUF cần tối thiểu 3,85 GB RAM khả dụng khi khởi động, dừng khi dưới 475 MB hoặc quá 650 giây mỗi lần gọi. Đây là ngưỡng bảo vệ. Khi thiếu RAM, giải phóng tài nguyên rồi chạy lại. Không có bản thu dở được công bố vào job.
- Để phục hồi VoxCPM2 trên chính máy này, giữ bản exe đã kiểm. Để dựng lại từ nguồn dùng [commit 934382ac](https://github.com/tc-mb/llama.cpp-omni/tree/934382acac27b2ae483caaa6d057f28739b26e4c), Visual Studio 2022 x64, CMake, Vulkan SDK, `glslc` và driver Vulkan. Từ checkout sạch của commit trên chạy các lệnh dưới. Chỉ build đích VoxCPM2. Hai bản vá hỗ trợ Windows, stdin UTF-8, bốn luồng và đường dẫn build ngắn. Nếu hash khác vì máy hoặc compiler khác thì cần review bản dựng và kiểm lại trước khi thay pin. Không bỏ qua kiểm hash hoặc tự nhận binary mới.

```powershell
git apply --ignore-space-change "$repo/v2/voxcpm2-build/port-win.diff" "$repo/v2/voxcpm2-build/short-path.diff"
$env:CL = '/MP2 /utf-8'
cmake -S . -B build/vk -G "Visual Studio 17 2022" -A x64 -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_OPENSSL=OFF -DGGML_CUDA=OFF -DGGML_VULKAN=ON -DGGML_NATIVE=ON -DGGML_CCACHE=OFF -DBUILD_SHARED_LIBS=OFF -DLLAMA_BUILD_TOOLS=ON
cmake --build build/vk --config Release --target voxcpm2-cli --parallel 2
Get-FileHash -Algorithm SHA256 build/vk/bin/Release/voxcpm2-cli.exe
```

## Worker Kaggle T4 tùy chọn

1. Chỉ khi người dùng cho phép gửi đúng nội dung ra ngoài, xem cả `text` và `instruct` từng câu. Lệnh mặc định không khởi chạy Kaggle. Đặt `"kaggle":true` ở câu `qwen3` hoặc `voxcpm2` dùng `design` và chạy `& $tts -B $tool --kaggle` với tên cờ đầy đủ. Thiếu một trong hai điều kiện thì dừng. Khi retry, cờ chỉ cần cho những câu được thu lại trên T4.
2. Cần Kaggle CLI, tài khoản có GPU và Internet trên worker, cấu hình cục bộ hợp lệ tại `~/.kaggle` hoặc `KAGGLE_CONFIG_DIR`. Với token riêng cần cả `KAGGLE_USERNAME`. Không đưa secret vào script hoặc job. Kiểm xác thực trước khi gửi. Lỗi quyền, cấu hình, quota, thời hạn, T4, hash hoặc đầu ra đều dừng, không đổi engine ngầm. Kiểm tra tên phiên riêng đã in trước khi thử lại nếu gián đoạn.
3. [Launcher](voice_kaggle.py) tạo script riêng với đúng năm trường nội dung gồm engine, language, voice, text và instruct, cùng mã worker và thông số công khai. Không gửi tên job, caption, mẫu âm, profile hay cue. Dữ liệu được duyệt có thể còn trong phiên riêng trên Kaggle. Không dùng với tài liệu cấm chuyển. [Worker](voice_worker.py) kiểm GPU T4, [hash các gói](kaggle-voice-requirements.txt), checkpoint đầy đủ và trả WAV với biên nhận. Qwen3 dùng FP16, VoxCPM2 FP32 trên GPU. Kết quả có thể khác bản GGUF. Kiểm `offline`, `worker`, từng WAV và buộc nghe lại. Đường mới đã test mô phỏng, chưa gửi job production thật.

<a id="asr"></a>

## Tùy chọn đối chiếu lời tự động

Dùng các biến ở phần cài đặt. Môi trường dưới đây dùng hai wheel [sherpa-onnx 2.0.4](asr-requirements.txt) cho CPython 3.11 Windows x64. Cài riêng để giữ môi trường TTS hiện có. Chỉ dùng lệnh pip khi thư mục đích còn mới. Không cần cài ASR để ghi âm thông thường.

```powershell
& $tts -B -m pip install --only-binary=:all: --no-compile --require-hashes --target "$root/asr-lib" -r "$repo/v2/asr-requirements.txt"
& $tts -B $tool --fetch-asr
# Tùy chọn kiểm chéo. Lệnh này cũng kiểm lại bộ cơ bản.
& $tts -B $tool --fetch-asr viet-asr+pho
```

- [Viet-ASR](asr-lock.json) gồm bốn tệp INT8 và từ vựng, tổng 81.642.792 byte. [PhoWhisper](pho-lock.json) cần thêm gói tải 293.526.794 byte, giữ ba tệp 375.430.916 byte sau khi giải nén. Chừa chỗ cho cả gói tạm và tệp đích. CLI kiểm số byte, SHA-256 và revision, từ chối file sai. Cache ở `runs/local-acting/cache/asr/<revision>`. Chỉ `--fetch-asr` tải model ASR bằng curl.exe.
- Sau khi tải, thu trong thư mục job bằng **một** trong các lệnh sau thay lệnh thu mặc định. Muốn dùng lại câu chưa đổi, dùng `--retry` trước preview. Muốn kiểm bằng ASR toàn bộ câu trong job mới, bật nó ngay từ lần đầu.

```powershell
& $tts -B $tool --asr-model viet-asr --suggest-retry
# Hoặc
# & $tts -B $tool --asr-model viet-asr+pho --suggest-retry --align
# Sau khi nghe và xác định câu lỗi
# & $tts -B $tool --retry ask --suggest-retry
```

[voice_asr.py](voice_asr.py) đọc WAV đã hậu kỳ, đổi bản sao sang mono 16 kHz trong bộ nhớ. Viet-ASR dùng CPU hai luồng, tìm kiếm chùm tối đa tám nhánh và đệm biên. Máy nhận dạng không nhận trước kịch bản. Bước đối chiếu sau nhận dạng bỏ tag qua `clean_text`, giữ dấu tiếng Việt và so chuỗi từ. Số thông dụng 0–99 được chuẩn hóa thành lời, chuỗi dài hơn và số có 0 ở đầu được tách từng chữ số. Kiểm thủ công ngày giờ, tên riêng, cách đọc số và từ ngoại ngữ.

Ở chế độ `viet-asr+pho`, chỉ chuyển câu nghi sai lời dài tối đa 20 giây sang PhoWhisper ba luồng. Nếu lượt hai có lời và không đề nghị thu lại, lưu `ASR_DISAGREE` cùng cả hai bản chép. Vẫn giữ cảnh báo về biên sóng. Với câu dài hơn ngưỡng, giữ đề nghị đầu và thêm `ASR_VERIFY_TOO_LONG`. Khi thu lại, CLI kế thừa chế độ đã pin nếu nhất quán, chỉ chạy lại cho ID được chọn và giữ kết quả cũ trên câu không đổi.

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

- Riêng VieNeu mặc định `temperature=0.8`, `top_k=25`, `top_p=0.95`, `repetition_penalty=1.2`, `babble_retries=2`. Tương ứng nhiệt độ ≥ 0, k nguyên 0–1024, p trong (0,1], hệ số lặp > 0 và số lần thử lại nguyên ≥ 0. Tùy chọn cuối điều khiển bộ phát hiện nói thêm của SDK cho đoạn rất ngắn. Nó không sửa được mọi lỗi hụt âm. Không dùng `style`, giữ speed 1. Khi text chứa chỉ dẫn, soạn phụ đề tương ứng hoặc dùng phần lời đã gỡ tag.
- Lần đầu tạo `<id>.raw.wav` với đỉnh 24.000, `<id>.wav` đã hậu kỳ và `voice.json`. Cả hai tệp là mono PCM16 48 kHz. Dùng ID ASCII bắt đầu bằng chữ, tối đa 63 ký tự gồm chữ, số, gạch ngang hay gạch dưới. Đừng dùng tên hệ thống, music, speech, bgm, sfx, mix, reactions hoặc ID chỉ khác nhau về hoa thường. Kiểm âm đầu, cuối, ngắt, số, tên riêng và diễn xuất từng vai. Chia lời quá dài thành nhiều câu nếu nhịp hoặc phát âm chưa đạt.
- Trước preview, thu lại với cùng `--dict` nếu ban đầu có dùng. Được sửa câu, giọng và thông số của ID thu lại. Khi đổi từ điển, chọn tất cả ID có chuỗi âm vị thay đổi. Câu không đổi âm vị giữ nguyên WAV và thông tin của lần thu gốc. Danh sách ID phải giữ nguyên. Bản thu đang dùng có một dòng log mỗi ID. `calls` và `elapsed` thuộc lệnh gần nhất. `.voice-history/` giữ log cũ cùng WAV và timing đã thay, ngoài gói giao. Nếu đổi giới hạn thời lượng, chọn lại ID đó. Sau khi thu lại, nghe lại, cập nhật phiếu nghe theo hash mới, chạy lại score và QA. Không khôi phục duyệt từ phiên trước.
- `--align` tạo `<id>.mouth.json` với hash WAV và cue Rhubarb phonetic. Khi retry một câu đã căn miệng, tự căn lại kể cả khi bỏ cờ. Cue chỉ là hình miệng gợi ý. Khi cần lip-sync, tự đối chiếu hình với âm, không suy ra đã đạt mức âm vị. Sau preview chuyển sang revision mới theo [quy trình](../AGENTS.md). Khi cần dùng lại take, sao chép bộ `lines.json`, từ điển, WAV, timing và `voice.json` cùng lịch sử sang vùng làm việc mới trước khi retry. Nếu tiến trình bị ngắt đột ngột, kiểm tra tiến trình, hash và bản lưu trước khi xử lý khóa `.voice-busy`.

<a id="cues"></a>
## Phản ứng ghép vào lời

| Tag tiếng Việt | Tag tiếng Anh ví dụ |
| --- | --- |
| [cười nhẹ] | [chuckle] |
| [cười phá], [cười] | [laugh] |
| [cười khẩy] | [scoff] |
| [thở dài] | [sigh] |
| [hắng giọng] | [clear throat] |
| [giật mình] | [gasp] |
| [nức nở] | [sob] |
| [ngáp] | [yawn] |
| [ho] | [cough] |
| [ngập ngừng] | [um] |
| [trầm trồ] | [wow] |
| [hụt hơi] | [pant] |

- Dùng `text` có cả tag và lời, chẳng hạn `"[cười nhẹ] Cầm ly lên, mình đi thôi!"`. [Danh sách alias](dialogue.py) nhận cả dạng không dấu. Caption tự bỏ tag, caption viết tay chứa tag bị chặn. `cueMode` mặc định `hybrid`. Chỉ dùng `native` để đối chứng ba nhóm tag cũ của VieNeu. Không ghép trùng bằng `reactions`.
- [24 bản cắt CC0](vocal-cues/sources.json) gồm hai mẫu mỗi nhóm. Đối chiếu SHA-256, nguồn, tác giả, giấy phép, điểm cắt trong MP3 gốc và hash bản WAV. [Bộ ghép](vocal_cues.py) kiểm WAV đã cắt 44,1 hoặc 48 kHz, đổi tần số nếu cần. `cueBank` mặc định `auto` dùng trung vị cao độ phần lời. Từ 165 Hz chọn `high`, còn lại chọn `low`. Có thể chỉ định tay một trong hai. Đây là phép đo quãng giọng, không xác định giới tính.
- `cueMatch` mặc định `none`. Chọn `rubber` để đổi cao độ và giữ formant, `praat` để thử đổi cả hai. Cần Parselmouth để đo và FFmpeg có bộ lọc Rubber Band. Tỉ lệ cao độ 0,85–1,17 và formant 0,93–1,09. Khi thiếu phần hữu thanh hoặc Praat thất bại thì dùng Rubber Band dịch formant và ghi lý do. Chỉ biến đổi mẫu phản ứng. Khảo sát BALANCE trước tích hợp có 14/24 lượt đạt mức tạm khớp trở lên với cách này. Chưa chứng minh liền giọng mọi câu.
- Mục tiêu −20 LUFS cho lời, phản ứng thấp hơn 2–4 dB tùy loại, dùng RMS khi thiếu số đo LUFS. Nối chéo 18 ms (864 mẫu). Xem `cuePlan`, `composition.bank`, `pitchHz`, `speechFlags` và `segments[].source`, `match`, `rawStart`, `rawEnd` trước trim và co thời gian. `sound.score` giữ nguồn. Nghe khoảng ngắt, màu giọng và chất phòng hai phía mối nối. Những mẫu này là hiệu ứng từ người khác, không dùng làm dữ liệu sao giọng. Khi cần đúng người nói phải có bản thu đã xác minh.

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
- `EARLY_ONSET` báo khi 10 ms đầu chưa chạm ngưỡng nhưng 20 ms đầu vượt −38 dBFS. Máy có thể chép đúng chữ đã hụt. Dùng cả kiểm biên và [ASR](#asr). Khi bật ASR, `checks.asr` ghi bản chép, SHA-256, độ giống, chênh lệch theo vị trí, cờ, thời gian và `secondOpinion` nếu có. `ASR_FIRST_WORD` đánh dấu khác đầu câu, `ASR_ONSET` khi có thay đổi phụ âm đầu, `ASR_MISSING` thiếu, `ASR_EXTRA` thừa, `ASR_WORD_CHANGE` thay từ, `ASR_MISMATCH` khi độ giống dưới 0,8. Độ giống từ không đo được độ tự nhiên hoặc trọng âm.
- `voice.json.preflight` luôn có `flaggedIds`, `retryCandidates`, `transcribedIds` và `listeningRequired`. `--suggest-retry` chỉ in thêm ID ưu tiên nghe. Biên bất thường, mất phụ âm đầu, chèn/xóa từ, chênh số từ lớn khi thay cụm, bản chép rỗng hoặc điểm dưới 0,5 có thể dẫn tới gợi ý. Khác một từ quan trọng có thể chỉ có cờ. Không tự sửa lời hay cấp PASS. Khi không chạy ASR, danh sách vẫn dùng kiểm biên.
- Vẫn nhận `--asr-model "đường-dẫn-model.bin"` với whisper.cpp đa ngôn ngữ cục bộ và bộ lọc whisper của FFmpeg. Truyền lại đường dẫn khi retry. Cả ba lựa chọn đều dừng nếu không có model hoặc runtime đã yêu cầu.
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

## Nghe trong VS Code

Dùng Python video, NumPy, SciPy và FFmpeg có libmp3lame. Từ gốc project chạy `python -B v2/audio_preview.py "đường-dẫn/master.mp4"`. Có thể thêm `--out "runs/v2/duyet/ten-rieng.mp4"` ngoài thư mục master và các gói giao. Mặc định là `runs/v2/audio-previews/<SHA-256 master>/listen-mp3.mp4`. Mở tệp in ra bằng trình phát video của editor.

[audio_preview.py](audio_preview.py) nhận H.264 + AAC 48 kHz mono hoặc stereo có tiếng. Sao luồng hình, đổi riêng audio sang MP3 stereo 192 kb/s, so hash hình, thời gian, lệch sóng tối đa 2 ms, tương quan trên 0,95 cho mỗi kênh có tín hiệu và kiểm lại hash master. Đường dẫn đã có file sẽ được xác minh, không ghi đè. Dùng tên mới nếu khác bản. Bản nghe có nén lại, không dùng làm nguồn phối, kiểm master hoặc giao thay master. Khả năng phát phụ thuộc codec của editor cụ thể.

Trên VS Code 1.151.1 đã thử, trình phát mặc định không tự chạy. Khi bật `mediaPreview.video.autoPlay`, trình xem tích hợp tạo thẻ video có `autoplay muted`. Nếu thanh phát đang hiện loa tắt, bật tiếng bằng điều khiển của trình phát. Tạo bản MP3 chỉ xử lý phần thiếu codec. Công cụ không thay đổi cấu hình hoặc âm lượng của người dùng.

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

Với người thật, chọn một đoạn liền 5–8 giây, đủ âm đầu cuối, ít vang, giọng tự nhiên, không nhạc hay người nói khác. Nghe trước, giữ bản gốc riêng. Khi trích đoạn, ghi hash gốc, mốc cắt, hash đoạn dùng và bằng chứng đồng ý sao giọng. Giấy phép bộ dữ liệu không tự chứng minh đồng ý. Kiểm đúng người nói và ngôn ngữ, không dùng `synthetic-test` cho giọng người.

Bước `speaker-permission` trộn về mono, khử thành phần DC, tìm biên bằng cửa 10 ms ở −40 dB so với RMS lớn nhất, giữ đệm tới 120 ms hai bên, chỉnh vùng có tiếng về khoảng −20 dBFS RMS, tăng tối đa 20 dB và chặn đỉnh ở 0,85. Hồ sơ ghi `conditioning` cùng hash PCM tạm. Xem lại mẫu khi có `SHORT_REFERENCE`, `POSSIBLE_CLIPPING` hoặc `CHECK_NOISE_OR_CONTINUOUS_SPEECH`. Mặc định dùng denoiser ONNX. Chỉ thêm `--no-denoise` vào lệnh enroll cho bản đã nghe xác nhận sạch. Đối chiếu ít nhất hai câu mới với gốc, nghe dấu, phụ âm, hơi và nhịp trước khi phối chung.

Trong `lines.json` đặt `"voice":"Vai A"`. Bộ lưu riêng [voice_profiles.py](voice_profiles.py) giữ vector, mã âm thanh, thời điểm, checksum và metadata trong `runs/local-acting/private-voices/`. Không sửa `lib/vieneu/assets/voices_v3_turbo.json`. Mỗi tên chỉ enroll một lần. Giữ hồ sơ riêng tư như dữ liệu giọng nói, giới hạn truy cập trên máy và không đưa vào Git, log công khai hay gói video. CLI kiểm khai báo và hash, người vận hành phải đối chiếu căn cứ thật. Dừng dùng khi rút đồng ý. Gói nội bộ không tự cho phép công bố.

Chạy `python -B -m unittest discover -s v2 -p "test_*.py" -v` từ gốc repo với Python video và FFmpeg. [Bằng chứng và giới hạn](VOICE-VERIFICATION.md) tách kết quả nghe Anh → Việt khỏi Việt → Việt chưa kiểm chứng. Unit test không đánh giá chất lượng diễn xuất.
