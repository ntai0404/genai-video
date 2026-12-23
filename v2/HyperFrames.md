# HyperFrames 0.10.63 → picture.mp4 · V0.2.1

Đường tùy chọn cho một composition HTML đã duyệt. [Chọn cách làm](README.md#method) trước. Công cụ tạo lớp hình và biên bản. [Studio](studio.py) vẫn sở hữu nháp, phê duyệt, ghép tiếng, kiểm nguồn, QA và giao gói. Không cần chạy npm, trình duyệt hay cài HyperFrames khi **chỉ** kiểm hoặc ghép lại picture đã ghim.

## 1. Chuẩn bị một máy Windows x64

Dùng Python 3.11 của [môi trường video](../README.md) với Pillow, NumPy, OpenCV, SciPy. Cài sẵn Node x64 24.3.0 kèm npm 11.4.2 và FFmpeg/ffprobe 8.0.1 Gyan full build có libx264 trên PATH. Lấy [bộ Node 24.3.0](https://nodejs.org/dist/v24.3.0/) và [bộ FFmpeg Gyan](https://github.com/GyanD/codexffmpeg/releases/tag/8.0.1) hoặc dùng bộ cài nội bộ đã xác minh. Chọn đúng bản **full**, không dùng bản shared hay essentials. npm dùng trong bước cài là `node_modules/npm/bin/npm-cli.js` cạnh node.exe. npm.cmd toàn cục có thể báo phiên bản khác. SHA-256 của ba tệp thực thi nằm ở [lock](hyperframes-lock.json). Sai hash thì dừng, không tự thay khóa.

Từ gốc repo, PowerShell. Áp dụng cho toàn bộ lệnh dưới đây, kiểm `$LASTEXITCODE` sau mỗi lệnh native và dừng khi khác 0.

```powershell
$repo = (Get-Location).Path
$py = (Get-Command python.exe).Source
$hf = Join-Path $repo 'v2/hyperframes.py'
$studio = Join-Path $repo 'v2/studio.py'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = Join-Path $repo 'v2'
$node = (Get-Command node.exe).Source
& $node --version
& $node (Join-Path (Split-Path $node) 'node_modules/npm/bin/npm-cli.js') --version
Get-Command node.exe,ffmpeg.exe,ffprobe.exe | ForEach-Object { Get-FileHash -LiteralPath $_.Source }
```

**Cài offline.** Trên máy đã chuẩn bị, chuyển nguyên `runs/hyperframes/downloads/` sang máy đích cùng đường dẫn tương đối. Bộ này gồm npm cache `npm/_cacache`, `chrome-headless-shell-win64.zip`, ba TTF và hai OFL.txt theo đúng tên trong lock. Không cần sao chép hai khảo sát hoặc lấy file trong job cũ.

```powershell
& $py -B $hf install
& $py -B $hf verify
```

**Máy chưa có cache.** Chỉ trong bước chuẩn bị có quyền mạng, thay lệnh install bằng `& $py -B $hf install --fetch` rồi verify. Lệnh này cho phép tải các tệp thiếu theo URL đã khóa và chạy npm ci với registry công khai. Nó không tải Node, FFmpeg, giọng hoặc dữ liệu người dùng. Các lệnh dựng không có tùy chọn tải. Không thêm CDN để chữa lỗi tải. Nếu bộ cài đã tồn tại, install chỉ kiểm tra. Khi hỏng, cách ly đúng thư mục phiên bản bị lỗi, khôi phục bộ tải đã xác minh rồi cài lại.

| Vị trí | Vai trò |
|---|---|
| [hyperframes-lock.json](hyperframes-lock.json) | Khóa SHA-256 của bộ bootstrap, Chrome for Testing 158.0.8127.107, font theo commit Google Fonts, JS vendor, CLI và cây tệp cài. |
| [hyperframes-npm-lock.json](hyperframes-npm-lock.json) | npm v3 lockfile cho phiên bản trực tiếp và phụ thuộc bắc cầu. `npm ci --ignore-scripts --no-audit --no-fund` mặc định thêm `--offline`. |
| `runs/hyperframes/0.10.63/` | Bản riêng của node.exe, FFmpeg, ffprobe, package-lock, node_modules, Chrome Headless Shell và vendor. Cài trong thư mục tạm mới, kiểm xong mới đặt vào vị trí này. |
| `runs/hyperframes/` | Hồ sơ, cache và bản sao staging từng lệnh là tạm thời. Cache bộ cài nằm riêng trong downloads. Git bỏ qua runs. |

[Trình cài](hyperframes_runtime.py) kiểm digest cây node_modules và Chrome, kể cả JS phụ thuộc và DLL. Hai log debug cạnh Chrome không tham gia digest. Bản khóa này dành cho Windows x64. Đổi trình duyệt, bản npm, nền tảng hoặc bản phát hành phải kiểm lại bằng render và decode trước khi thay lock. Đã kiểm cài offline hai lần trên máy có các công cụ bootstrap. Chưa thử tải mới toàn bộ qua mạng trên máy trắng.

## 2. Chọn nguồn hình và ghim vendor

Ví dụ tạo một job **mới**. Không dùng thư mục khảo sát hay `v2/jobs/` để chạy lệnh dựng.

```powershell
$job = 'hf-' + [guid]::NewGuid().ToString('N')
$work = Join-Path $repo "runs/v2/$job"
New-Item -ItemType Directory -Path $work | Out-Null
Push-Location $work
& $py -B $hf vendor gsap.min.js BeVietnamPro-ExtraBold.ttf BeVietnamPro-Medium.ttf IBMPlexMono-Medium.ttf
```

Tùy cảnh, thêm `& $py -B $hf vendor three.min.js` hoặc `& $py -B $hf vendor lottie_light.min.js` hay `lottie.min.js`. Chỉ lấy thư viện dùng thật. Dùng đúng tên `three.min.js` để lint nhận ra mã vendor. Three.js r180 trên npm là module. Bước cài dùng esbuild 0.28.2 đóng gói `three/build/three.module.min.js` thành IIFE cung cấp `window.THREE`, giữ thông báo và kiểm lại byte. Không chỉ đổi tên tệp module. Với Lottie, dùng SVG và dữ liệu animation cục bộ, đặt `autoplay: false`, rồi gọi `goToAndStop(i, true)` theo frame trên timeline. Khi cần chuyển FPS, đổi theo thời gian giây sang FPS riêng của animation. So snapshot đầu, giữa và cuối để xác nhận tua thực sự đổi hình.

**Quyền và nguồn.** Các nhãn dưới đây thuộc từng lớp mã hoặc tài nguyên. Quyền của nội dung, nhãn hiệu, giọng người và mục đích phân phối cần xét riêng. Gói nội bộ vẫn ghi publication NOT_ASSESSED.

| Lớp | Ghi nhận |
|---|---|
| [HyperFrames](https://github.com/heygen-com/hyperframes/blob/v0.10.63/LICENSE) | Apache-2.0. Giữ giấy phép, thông báo áp dụng và ghi sửa đổi khi phân phối lại mã. |
| [GSAP 3.14.2](https://gsap.com/standard-license/) | GSAP Standard License. Giữ header. Kiểm điều khoản riêng trước khi dùng trong sản phẩm soạn thảo hình động. |
| [Three.js r180](https://github.com/mrdoob/three.js/blob/r180/LICENSE), [Lottie Web 5.13.0](https://github.com/airbnb/lottie-web/blob/5.13.0/LICENSE.md) | MIT. Vendor kèm thông báo tương ứng. |
| [Be Vietnam Pro và IBM Plex Mono](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl) | OFL 1.1. Vendor kèm thông báo cho từng họ font. Chờ `document.fonts.load` và xem dấu của chính câu đã chọn. |
| Chrome Headless Shell, FFmpeg Gyan và codec | Dùng bản đã kiểm trên máy. Lưu thông báo của binary. Không đưa runtime vào gói phim hay Git. |

## 3. Thiết kế và vòng kiểm

Khi lời dẫn nhịp, làm [thu và duyệt take](VieNeu.md) **trước** khi tính cue. Viết `plan.json` UTF-8 với các trường của [job V0.2.1](../AGENTS.md). Chỉ bốn trường dưới đây cần cho bước hình. Phần còn lại bắt buộc khi qua studio. Ghi FPS và thời lượng dạng chuỗi. Đặt chiều chẵn, nguồn tỷ lệ chính xác. Ví dụ 1280×720, 720×1280 hay 1080×1080.

```json
{"width":1280,"height":720,"fps":"30","seconds":"4"}
```

Ví dụ tối thiểu cho `hf/index.html` cùng profile. Dựng theo thời gian tuyệt đối để tua được, không phụ thuộc đồng hồ hệ thống. Tránh random không seed và animation tự chạy. Với nhiều lớp, đồng bộ theo timeline gốc.

```html
<!doctype html>
<html lang="vi" data-fps="30"><head><meta charset="utf-8">
<style>
@font-face{font-family:Be;src:url(BeVietnamPro-ExtraBold.ttf);font-weight:800}
body{margin:0}main{position:relative;width:1280px;height:720px;overflow:hidden;background:#142638}
#title{position:absolute;left:100px;top:260px;color:#fff5dc;font:800 84px Be}
</style><script src="gsap.min.js"></script></head>
<body><main data-composition-id="film" data-start="0" data-duration="4" data-width="1280" data-height="720">
<div id="title">Đường chân trời</div>
<script>
document.fonts.load("800 84px Be").then(()=>{
  const tl=gsap.timeline({paused:true});
  tl.fromTo("#title",{x:0},{x:360,duration:4,ease:"none"});
  window.__timelines=window.__timelines||{};
  window.__timelines.film=tl;
});
</script></main></body></html>
```

Thêm `hf/index.motion.json` khi cần kiểm thời điểm xuất hiện, thứ tự hoặc không vượt biên.

```json
{
  "duration":4,
  "assertions":[
    {"kind":"appearsBy","selector":"#title","bySec":0.8},
    {"kind":"staysInFrame","selector":"#title"}
  ]
}
```

```powershell
& $py -B $hf lint
& $py -B $hf check --samples 12
& $py -B $hf motion
& $py -B $hf snapshot --at 0,1.2,3.9
& $py -B $hf snapshot --at 1.2 --zoom '#title'
& $py -B $hf render --samples 12
```

- `check` dùng CLI thật, không cache. Nó tự đọc motion nếu có. `motion` là cách yêu cầu bắt buộc có file, được bật và lấy mẫu. Bỏ lệnh motion khi không khai. Dùng `--plan settings.json` thay plan.json khi dựng từ cấu hình đã chuẩn bị riêng. Không ghi đè job đã có picture hay duyệt.
- `snapshot` nhận giây thập phân trong [0, duration), tách bằng dấu phẩy. Muốn soi frame i tại FPS F, dùng i/F dưới dạng số thập phân. `--zoom` chụp mật độ 2× theo selector. Mở các PNG ở thư mục `hf-proof/snapshot-…/frames/`, đọc stdout, stderr và result.json đúng lượt. Chú ý chữ sát mép, dấu, tương phản và thứ tự. Không dùng crop zoom để kết luận toàn khung.
- `render` tự chạy lại lint và check trên bản nguồn vừa ghim, không tin kết quả cũ. Cờ xuất MP4 gồm `--workers 1 --quality looks --crf 16 --refuse-outside-files --no-best-effort` và FPS theo profile. Hai cờ cuối thuộc lệnh render của CLI 0.10.63. Mọi lệnh xem hoặc kiểm đều qua cùng bước kiểm nguồn và chặn mạng. Lỗi ở bất kỳ bước nào phải dừng. Cảnh báo có thể vẫn trả 0, đọc `check.stdout` và xem hình trước khi duyệt. Điều kiện motion sai phải chặn.
- 2D HTML/CSS/SVG mặc định `--no-browser-gpu`. Với WebGL hoặc cảnh cần tăng tốc, thêm `--browser-gpu` ở check, motion, snapshot và render. Cờ này chọn GPU trình duyệt, không đổi sang mã hóa GPU. Kiểm `gpuFlags`, ảnh và log, không suy có Iris Xe chỉ từ cờ. Trên i7-1165G7 đã thấy ANGLE D3D11. Không bật GPU mặc định cho mọi job.
- Để kiểm độ lặp, dựng cùng nguồn ở hai thư mục mới và so `files`, `browser`, `profile`, `sha256` trong biên bản. Trên máy thử, ví dụ bốn giây bên trên cho cùng hash ở hai lượt. Bản đầu của phim “Ba lớp, một vòng” có sai khác ở viền chữ khi thay đổi `scale` theo từng phần nhỏ của pixel dù chỉ dùng phần mềm một worker. Giữ nguyên chuyển động máy và đổi tiêu đề sang `translateY` theo pixel nguyên, hai lượt dựng đủ 513 khung của bản sửa cho cùng hash. Với composition UI Orbit, hai lượt phần mềm trên cùng nguồn vẫn khác 156/420 khung giải mã. Sai khác tuyệt đối trung bình trên 420 khung là 0,37 trên thang 255 của các kênh màu. Không suy rộng kết quả lặp byte của một phim cho mọi HTML, GPU hoặc phiên bản driver. Khi cần ghép lại tiếng với hình giữ nguyên từng byte, tái dùng `picture.mp4` đã ghim.
- Với `<video>`, dùng tệp cục bộ, đặt muted, khai ID, thời điểm, thời lượng và track. Hạn chế `backdrop-filter: blur` trên video, dùng lớp màu bán trong suốt khi đủ. Xem log để phân biệt DrawElement và screenshot. Kiểm frame nguồn, vùng crop, tracking, wipe và đúng đoạn qua master. HyperFrames có thể chọn screenshot khi hiệu ứng không tương thích. CLI có thể thử tải OpenCV.js cho dò mặt. Bộ chặn từ chối trước khi gửi, ghi `optionalDenied`. Phép dò đó chưa được thực hiện. Nếu cần kiểm, duyệt trực tiếp hoặc dùng phép kiểm local đã xác minh.

## 4. Đưa hình vào hợp đồng hiện có

Lớp câm là H.264 yuv420p, một stream, pixel vuông, CFR từ PTS 0. Công cụ bỏ tiếng nhúng bằng stream copy và dùng chính `studio.picture_preview` giải mã đủ N frame, kiểm kích thước, FPS và từng PTS. `picture.receipt.json` giữ SHA-256 của nguồn, công cụ, lock, file kết quả, số frame, profile, phiên bản, đối số, chế độ GPU, thời gian và hash log. FPS dựng tính bằng N chia thời gian lệnh render, riêng với chi phí lint, check và kiểm chứng. Giữ thư mục `hf-proof` ở workspace để tra log.

Dùng Python từ thư mục job với PYTHONPATH như trên. Một **đoạn** score.py cho lời dẫn, nhạc và hiệu ứng tùy chọn theo [hợp đồng sound.score](VieNeu.md).

```python
import hyperframes, sound
from contracts import read

plan = hyperframes.bind(read("plan.json"))
# Chỉ liệt kê đúng các tệp do phiên này viết. Bỏ index.motion.json nếu không dùng.
authored = {f: "support" for f in (
    "plan.json", "lines.json", "listening.json", "score.py",
    "hf/index.html", "hf/index.motion.json",
)}
sound.score(plan, creator="Tên người hoặc nhóm thực hiện", authored=authored, captions="sidecar")
```

- `bind` trả bản sao plan. Trước khi ghép tiếng, hàm đối chiếu profile và hash hình, nguồn, công cụ, các cờ chạy, motion và `hf-proof/<proof>/result.json` cùng SHA-256 của cả stdout lẫn stderr. Đừng xóa hoặc sửa thư mục bằng chứng trước bước này. Sai biên bản thì dựng lại ở revision mới. Hàm thêm picture, visual, engine, attempt có mẫu thật, quyền cho đầu ra và vendor đã ghim. Mặc định gắn các đầu vào hình cho shot chính phù hợp với một composition. Nếu đã chia shotAssets thủ công, tự gắn **đúng** đầu vào từng shot và khai riêng layer. Không trộn nguồn scene.py hay engine khác vào cùng một lần bind.
- Tự khai `required`, `grounding` và `rights` cho các nguồn còn lại. Thiếu provenance vẫn bị chặn. Không tự gắn nhãn sáng tác cho media tải về. Giữ bản chuẩn và phép đối chiếu cả khi HTML dùng bản biến đổi. Giữ hình nhập trong `visual` và bản chuẩn đúng shot. Nguồn thật vẫn qua [hợp đồng nguồn](README.md#sources) và kiểm trên master. Có thể thêm JS, font và ảnh đã duyệt. Job câm lưu `settings.json` từ kết quả bind sau khi bổ sung *đầy đủ* quyền, bỏ sound.score, không tạo stem giả.
- Lấy cue từ WAV sau hậu kỳ. Với 48 kHz, biên frame i tương ứng `tick(Q(i) / Q(fps), 48000)` trong [contracts.py](contracts.py). Mốc sample s đổi sang frame bằng `tick(Q(s, 48000), fps)`. Dùng `sound.recording` và `sound.pace` với cùng lines, gap và tổng mẫu trước khi ghi bảng thời gian local. Khi cần dùng Rhubarb, thu với `--align`, so hash `take.alignment`, `id.mouth.json.source` và WAV, cộng offset đầu câu. Với miệng nhìn thấy, dùng `sound.rhubarb` và atlas đã khai, kiểm vùng trên master. Không suy ra lip-sync âm vị từ cue. Căn lại toàn bộ khi thay take.
- `sound.score(..., captions="sidecar")` tạo vi.srt, mix.wav 48 kHz, stem và settings. Phụ đề rời cần mở cùng tệp trong trình phát hỗ trợ. Khi cần burn-in, dựng chữ theo cue trước khi khóa hình và làm đúng hợp đồng font của studio. Không tự kéo âm thanh để bù sai thời lượng.
- `hf-proof/` và runtime nằm ngoài gói phim. Việc kiểm và ghép lại chính hình đã duyệt từ gói dùng `settings.json` cùng `picture.mp4`, không chạy lại `bind` trên gói đã đóng. Studio giữ các tệp khai báo, kể cả nguồn, biên bản và picture. Muốn tái sinh từ HTML, dùng cùng công cụ và lock trong workspace này, thư mục mới và duyệt lại. Dùng picture đã đóng gói khi chỉ ghép lại bản hình đã xác minh.

## 5. Kiểm và giao

Làm lần lượt [các bước duyệt](../AGENTS.md), không nối qua verdict khi chưa xem hoặc nghe. Trong thư mục job chạy `& $py -B score.py` khi có tiếng. Tiếp theo chạy từng lệnh `& $py -B $studio` với đối số preview, approve, render, qa, review, gate và deliver. Trước approve điền preview-review.json. Trước review điền observations.json từ review-form.json, đối chiếu từng engine:sN, dấu tiếng Việt, nguồn, chuyển động tại mốc và âm thanh từ MP4. Không đổi điều kiện gate. Để giao riêng dưới runs/, dùng bản sao tools theo AGENTS, không ghi đè job cũ.

```powershell
# Sau khi gate thành công, $job là ID thư mục mới chỉ chứa tên hợp lệ
$toolcopy = Join-Path $repo "runs/v2/$job-internal"
if (Test-Path -LiteralPath $toolcopy) { throw 'Cần đích trống' }
Copy-Item -LiteralPath .\tools -Destination $toolcopy -Recurse
& $py -B (Join-Path $toolcopy 'studio.py') deliver $job
# Chỉ cần khi master có tiếng. Tệp nghe phải nằm ngoài job và gói bàn giao.
& $py -B "$repo/v2/audio_preview.py" .\master.mp4 --out "$repo/runs/v2/audio-previews/$job-vscode.mp4"
Pop-Location
```

Bản nghe dùng MP3 stereo 48 kHz trong MP4 cho VS Code/Electron thiếu AAC. Trên VS Code 1.151.1 ở máy thử, WebView phát trọn bản MP3 ở tốc độ 1×, giải mã được cả hai kênh. Cùng hình từ master vẫn hiện nhưng WebView không giải mã được tiếng AAC. Kiểm tiếng master bằng trình phát có AAC hoặc giải mã trực tiếp trước khi kết luận thiếu tiếng. Không thêm bản nghe vào manifest. Bản nội bộ là master H.264 + AAC, vi.srt rời nếu có. Dùng `studio.py verify` và `gate` hiện hành trên thư mục biến thể đã giao.

## 6. Ranh giới offline và hồi quy

- Chỉ chạy HTML/JS tin cậy đã đọc. [Bộ lọc](hyperframes.py) kiểm cả cây `hf/` trước khi mở Node. Không đặt thư mục ẩn, cache, cấu hình cá nhân, junction hay symlink bên trong. Dùng đường dẫn tương đối đi xuống. HTML, CSS, JS, SVG và JSON tham chiếu URL ngoài, file thiếu trong thuộc tính tĩnh, đường dẫn tuyệt đối hay vượt thư mục sẽ bị từ chối. Namespace SVG chuẩn là định danh. Không tải từ CDN kể cả khi đã có bản sao trong cache.
- [Preload](hyperframes-offline.cjs) chặn fetch và kết nối Node ra ngoài loopback. Chrome dùng proxy cục bộ không phục vụ mạng, chặn phân giải host ngoài, tắt cập nhật nền và ghi log kiểm yêu cầu. Mỗi lệnh chỉ làm việc trên bản sao các tệp đã duyệt. Có kiểm soát nhiều lớp nhưng đây không phải sandbox chạy mã lạ. Hạn chế JS dựng URL động, không đặt secret hay tệp không dùng trong composition. Thiếu bằng chứng trình duyệt hoặc phát hiện yêu cầu mạng ngoài trong log thì dừng.
- Chạy từ gốc repo `python -B -m unittest discover -s v2 -p "test_*.py" -v`. [Test mới](test_hyperframes.py) mô phỏng CLI tùy chọn, dùng FFmpeg và gate thật trên dữ liệu tạm. Không đòi người dùng Pillow cài HyperFrames. Kiểm riêng renderer thực sau khi cài hoặc đổi máy.
