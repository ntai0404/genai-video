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

[Trình cài](hyperframes_runtime.py) kiểm digest cây node_modules và Chrome, kể cả JS phụ thuộc và DLL. Hai log debug cạnh Chrome không tham gia digest. Bản khóa này dành cho Windows x64. Đổi trình duyệt, bản npm, nền tảng hoặc bản phát hành phải kiểm lại bằng render và decode trước khi thay lock. Có hai digest đầy đủ. `treeSha256` gồm cả nhánh tùy chọn `@img/sharp-wasm32`, `@emnapi/runtime`, `tslib`. `treeWithoutSharpWasmSha256` dành cho cache Windows cũ khi npm đã bỏ qua cả nhánh đó. Chênh lệch quan sát được là 38 tệp và metadata của npm. Mỗi digest bao gồm cả `node_modules/.package-lock.json`. Không bỏ qua thư mục nào để cho cài đặt qua kiểm tra. Lệnh `verify` và biên bản in đúng digest thực dùng.

Đã kiểm `install --fetch` rồi `verify` trong cây thư mục mới, không có `runs/` hoặc cache có sẵn, trên Windows x64 đã có Python, Node và FFmpeg đúng hash. Log npm có 83 lần tải trúng đủ 83 mục hoạt động và 49 mục không cài theo nền tảng. Chrome, font và thông báo OFL được tải lại theo lock. Đã kiểm thêm bản nguồn trích từ Git với đúng bộ tải vừa tạo. Lần cài thứ hai dùng `npm ci --offline` và cả 83 gói đều đọc từ cache. Hai lần dựng ví dụ 120 khung ở mỗi môi trường cho cùng SHA-256. Thử truyền hash sai đã dừng trước khi xuất hình và biên bản. Chưa thử trên Windows hoặc driver khác.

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

### Chọn lớp dựng: DOM/SVG hay Canvas 2D / WebGL

- **Ưu tiên DOM/SVG** cho giao diện, chữ, nhãn chú thích và bảng biểu. Lớp này giữ được selector và bounding box để `motion`, `snapshot --zoom` và QA kiểm biên chữ, dấu tiếng Việt và chống chồng đè trực tiếp.
- **Dùng Canvas 2D hoặc Three.js WebGL** cho hình học, bản đồ, quỹ đạo, trường hạt và biến hình liên tục mà DOM/SVG khó biểu diễn mượt. Tránh dùng `ctx.fillText` trần thiếu kiểm biên chữ trên Canvas; khi cảnh có nhãn quan trọng, đặt lớp chữ bằng DOM/SVG phía trên hoặc đo hộp chữ rõ ràng rồi soi ảnh từng mốc.
- Khi cần hàm toán chuyển động, easing, lò xo, cửa sổ cảnh, camera 2D hoặc bộ phát số ngẫu nhiên deterministic (`createRng`), có thể chép [hyperframes-kit.js](hyperframes-kit.js) (MIT) vào `hf/` và khai báo trong `authored` như mã cục bộ, giữ nguyên phần thông báo giấy phép.
- Khi cần nội suy keyframe không vọt lố (`monotone`, `track`) hoặc lớp hậu kỳ quang học WebGL2 gọn (`celOptical`, `impastoRelief`, `threeLightPostConfig`), chép nguyên [hyperframes-cinema.js](hyperframes-cinema.js) (MIT) vào `hf/`, giữ nguyên thông báo MIT + commit SHA và khai trong `rights` với `kind: support` như `hyperframes-rig.js`. Luôn giữ lớp DOM chữ tiếng Việt nằm trên canvas quang học (`ensureTextOverlay`) để không làm nhòe dấu.

<a id="cinema-iris"></a>

### Quy tắc hậu kỳ quang học & ngân sách Intel Iris Xe

- **Bắt buộc GPU phần cứng cho WebGL2 + DOF/bloom.** Đo đối chứng trên Intel Iris Xe cho thấy WebGL2 có DOF/bloom rơi về SwiftShader chậm tới **~149×** (`23,5 ms` vs `3.507,9 ms`). Mọi cảnh dùng `threeLightPostConfig`, `celOptical` hoặc `impastoRelief` phải chạy `--browser-gpu` và xác nhận `gpu.json` phần cứng.
- **Mặc định tắt hạt phim động (`grain: false`).** Ở CRF 16, lớp hạt phim động toàn khung làm dung lượng tăng >2,5× (tắt `noGrain` giảm 60,2% dung lượng) và dễ gây rớt khung khi phát 1×. Ưu tiên vân giấy/chất liệu tĩnh bám nền.
- **Cảnh báo bitrate & tải shader trên Iris Xe.** Các shader giàu chi tiết tần số cao như `impastoRelief` chạy mượt (~6 fps render) nhưng có thể làm dung lượng H.264 CRF 16 tăng ~7× so với cảnh phẳng; kiểm tra dung lượng và phát 1× trước khi giao. Không nhồi cảnh quá nặng (thấu kính khúc xạ vật lý phức tạp ~5,4 s/khung, hoặc HD-2D nhiều pass GTAO/SSAA 2× đỉnh ~6,3 s/khung) lên Iris Xe — giữ `ssaa: 1`, `ao: false`, `dofSamples <= 32`.

<a id="rig-2d"></a>

### Nhân vật 2D có khớp

Chỉ dùng khi cần diễn bằng dáng hoặc tương tác. Chép nguyên [hyperframes-rig.js](hyperframes-rig.js) vào `hf/`, giữ hai thông báo MIT và SHA ở đầu tệp. Nạp sau `hyperframes-kit.js` bằng thẻ `<script src="hyperframes-rig.js"></script>`. Đây là mã hỗ trợ cục bộ. Khai `rights` cho bản chép với `kind: support`, nguồn, phiên bản, SHA-256, giấy phép và phạm vi như mục 4. Helper tùy chọn này không thuộc lệnh `vendor`.

`gait(t, opts)` nhận giây tuyệt đối, trả `hip` và hai `feet` gồm `knee`, `ankle`, `stance`. Điểm là `[x,y]` theo cảnh trước camera, y hướng xuống. `x` là hoành độ hông ban đầu, `ground` là độ cao mặt đất. `stride` là quãng đường cả hai bước trong `period` giây, `duty` là phần chu kỳ chân trụ (mặc định 0,62). Dùng `direction: -1` để đi sang trái. Giảm tốc bằng cách làm chậm thời gian bước tới lúc cả hai chân đặt xuống, giữ nguyên các mốc đất.

```js
const rig = HyperFramesRig;
const mouthAt = rig.rhubarb(takes); // Chuẩn bị một lần cho mỗi vai có thoại.
function drawAt(t) {
  const walkTime = 2 * HyperFramesKit.smootherstep(0, 2.8, t);
  const pose = rig.gait(walkTime, {x: 80, ground: 360, period: 1, stride: 40});
  const arm = rig.twoBoneIK([pose.hip[0], pose.hip[1] - 32], [168, 280], 48, 52, 1);
  const prop = rig.attachProp(arm, [4, 0]);
  drawActor(pose, arm, prop, mouthAt(t)); // Hàm vẽ SVG hoặc Canvas riêng của cảnh.
}
HyperFramesKit.bindTimeline(gsap, 4, drawAt);
```

- `twoBoneIK(gốc, đích, L1, L2, phía)` nhận phía gập ±1. Vẽ qua `joint` tới `end`. Khi `clamped` bật, đích quá gần hoặc quá xa. Chỉnh thân hoặc tầm bước để tiếp xúc đúng, không kéo chi tới đích cũ. Đích trùng gốc dùng hướng +x. `attachProp(arm, [dx,dy], rotation)` dịch từ bàn tay theo trục cẳng tay và trả `x, y, angle`, góc tính bằng radian. Với `rotate` trong thuộc tính SVG `transform`, đổi sang độ bằng `angle * 180 / Math.PI`.
- Thu `--align` và kiểm bằng `sound.rhubarb` trước. Đưa vào JS cục bộ mảng `takes` theo thứ tự của một vai. Mỗi phần tử có `start, end` là mẫu tuyệt đối 48 kHz từ `sound.pace` và `mouthCues` từ `id.mouth.json` theo giây trong take. Tra `mouthAt(t)` theo thời gian tuyệt đối của phim, kể cả khi nhân vật đứng lại. Khoảng `[start,end)`, ngoài lời trả `X`. Kiểm miệng trên master và căn lại khi đổi take.
- Tua hai chiều qua lúc chạm, nhả, đổi miệng. Xem ở 1×. Nếu thật sự cần nền cọ, có thể tạo ảnh tĩnh riêng bằng p5.brush cục bộ và khai nguồn cho ảnh. Không cần nạp p5.brush vào cảnh.

### Chọn GPU và kiểm tra phần cứng

- 2D HTML/CSS/SVG mặc định `--no-browser-gpu`, một worker. Với WebGL hoặc cảnh cần tăng tốc, thêm `--browser-gpu` nhất quán ở check, motion, snapshot và render. Mã hóa vẫn dùng CPU.
- Ngay trước lệnh GPU, [probe](hyperframes-gpu.cjs) dùng Puppeteer của bộ đã khóa, Chrome Headless Shell cùng chế độ ANGLE D3D11 và trang trắng offline. Kiểm tạo context WebGL2, ghi rồi đọc pixel, renderer không che tên, renderer và trạng thái WebGL của Chromium qua CDP. Xem `hf-proof/<lượt>/gpu.json` và `gpu.stderr`. Đã thử trực tiếp trên Intel Iris Xe. SwiftShader, WARP, software, thiếu bằng chứng phần cứng hoặc timeout 16 giây sẽ dừng. Kiểm driver và phiên desktop trước khi thử lại. Chỉ chọn phần mềm tường minh khi cảnh phù hợp.
- Job GPU chặn Chrome chạy sai cờ và thêm `--disable-software-rasterizer`. `gpuEvidence` liên kết hash của `gpu.json` với biên bản. Trên máy thử Intel Iris Xe, probe xác nhận D3D11 trong 2,25 giây và từ chối lần thử ép SwiftShader sau 1,86 giây. Đây là kiểm tra trước lệnh và xác nhận cờ của các tiến trình, không đo mức dùng GPU liên tục ở từng frame.
- **Ghi chú thực nghiệm Intel Iris Xe (Canvas 2D nhiều lớp).** Trong phép đo với các cảnh Canvas 2D sơn nhiều lớp chồng phức tạp, chế độ mặc định có thể bị nghẽn driver trên Iris Xe. Thử nghiệm bổ sung cho thấy tắt riêng tăng tốc Canvas 2D bằng cờ `--disable-accelerated-2d-canvas` trong khi vẫn giữ WebGL ở ANGLE D3D11 giúp các cảnh nặng về Canvas 2D hoàn tất trong vài giây thay vì quá hạn. Chưa bật cờ này mặc định cho mọi job; chỉ dùng làm hướng chẩn đoán khi gặp nghẽn Canvas 2D trên Iris Xe và đo đối chứng riêng.

### Khóa thời gian và kiểm chuyển động

1. Dùng thời gian tuyệt đối theo giây hoặc mẫu WAV. Đánh dấu sự kiện rời rạc bằng chỉ số nguyên. Giữ số lẻ cho dịch chuyển và góc quay chậm, cấm `Math.round` tọa độ để chữa sai lệch byte. Không áp xung nhảy bậc một khung lên thân vật thể, camera hoặc toàn khung. Dùng đường cong lên lực 2–3 khung tới phách và nhả mềm. Giảm biên độ theo kích thước. Ưu tiên đèn, phím và chi tiết tại nhịp. Xem đoạn chuyển ở 1×, đo tốc độ và gia tốc tại phách rồi mới quyết định FPS.
2. Tải font tiếng Việt cục bộ đúng độ đậm (không gọi CDN). Chờ `document.fonts.ready` và `await Promise.all([...document.images].map(im => im.decode()))` trước khi công bố timeline. Bỏ lazy loading, chờ ảnh tạo bằng JS và texture riêng. Bám trực tiếp GSAP clock / timeline tuyệt đối (ví dụ qua `HyperFramesKit.bindTimeline`) và dùng bộ phát số ngẫu nhiên deterministic (`createRng`) với seed cố định. Không lấy `Date.now`, thời gian thực, timer hay `requestAnimationFrame` tự trôi làm mốc. Tắt CSS transition và animation tự chạy. Với Web Animations API, pause rồi gán `currentTime` tại mỗi lần seek. Dựng được cùng trạng thái khi tua lùi.
3. Đọc `timingWarnings` trong biên bản. Đây là gợi ý từ mã nguồn do người dựng viết, có thể báo dư hoặc bỏ sót. Kiểm riêng chữ, bóng mờ và scale 3D khi có vùng lệch. Không thêm `will-change` cho tất cả lớp. So ảnh đúng độ phân giải trước khi chọn cách tách lớp.
4. Dựng hai lần ở hai thư mục mới, cùng nguồn, thời lượng, profile, worker và digest runtime. Không sao chép picture hoặc biên bản cũ. So `files`, `profile`, `runtimeTree`, `browser`, `commands[].argv`, `sha256`. Khi cần trùng từng byte, ở thư mục thứ hai chạy `& $py -B $hf render --samples 12 --expect-sha256 $digest` với `$digest` lấy từ `sha256` của biên bản thứ nhất. Lệnh vẫn dựng thật. Nếu khác, xem `hf-proof/<lượt>/comparison.json`, không có picture hay receipt mới để ghép. Khi phân tích khác biệt, dựng hai lượt bình thường rồi dùng `ffmpeg -v error -i picture.mp4 -map 0:v:0 -f framehash -hash sha256 -` để so từng hình giải mã. Một sai lệch nhỏ trước mã hóa có thể lan sang nhiều khung H.264. Không suy rộng độ lặp của một phim sang mọi HTML hoặc driver. Khi chỉ đổi tiếng, dùng lại hình đã ghim theo điều kiện của Studio.

Ví dụ nhấn phách bằng thời gian giây. Biên độ đạt cực đại đúng phách, vận tốc bằng không tại đỉnh và hai đầu. Khi đổi FPS, giữ mốc cue theo WAV.

```js
function ease01(t) {
  const u = Math.max(0, Math.min(1, t))
  return u * u * (3 - 2 * u)
}
function pulse(seconds, beatTime, fps) {
  const delta = seconds - beatTime
  return ease01(1 + delta * fps / 3) * (1 - ease01(delta / 0.25))
}
```

- Với `<video>`, dùng tệp cục bộ, đặt muted, khai ID, thời điểm, thời lượng và track. Ghim nguồn CFR và mốc bắt đầu, đặt `preload="auto"`, không tự gọi play hoặc seek cạnh tranh với engine. Nếu tự nạp khung video, chờ `seeked` và xác nhận PTS của khung đã giải mã trước khi chụp. Hạn chế `backdrop-filter: blur` trên video, dùng lớp màu bán trong suốt khi đủ. Xem log để phân biệt DrawElement và screenshot. Kiểm frame nguồn, vùng crop, tracking, wipe và đúng đoạn qua master. HyperFrames có thể chọn screenshot khi hiệu ứng không tương thích. CLI có thể thử tải OpenCV.js cho dò mặt. Chủ đích giữ offline, bộ chặn từ chối trước khi gửi và ghi `optionalDenied`. Phép dò đó chưa được thực hiện. Nếu cần kiểm, duyệt trực tiếp hoặc dùng phép kiểm local đã xác minh.

### Khoanh vùng khi hai lần dựng khác byte

Trên Windows x64 với một worker phần mềm, đã ghi hash luồng JPEG mà Chromium chuyển cho FFmpeg. Các vùng lệch xuất hiện ngay trước H.264, dù ảnh và thời gian đầu vào khớp. Cùng cờ CLI và cùng phiên bản chưa đủ đảm bảo độ lặp. Các phép đo dưới đây là trên hai cảnh 14 giây, 1280 × 720, 30 fps.

| Cảnh | Khung JPEG lệch trước khi sửa | Khung BGR lệch sau khi giải mã bản cũ | Cách xử lý theo vùng |
|---|---:|---:|---|
| Orbit | 22/420 | 174/420 | Tách lớp biến đổi của nút Covers và cửa sổ chi tiết. Vẽ một lần dấu × từ cùng đường nét SVG qua `Path2D` lên Canvas 120 × 120 khi hiển thị ở 20 × 20. Kiểm riêng phần mở ảnh cuối. |
| ISS | 26/420 | 32/420 | Thêm `will-change: transform` cho các nhãn có bóng di chuyển gồm `.pair`, `#idband`, `#idcity` và `#lower`. Không đổi video hay seek. Hai lần qua CLI cho cùng hash, khớp 420/420 khung. |

Phải so lại **cả đoạn** sau mỗi lần sửa. Ở Orbit, một cặp đầu khớp byte nhưng cặp tiếp theo lệch 39 khung cuối. Thay họa tiết xoay bằng Canvas vẫn lệch. Khi kiểm riêng 90 khung cuối, bốn lần đầu khớp, lần thứ năm lệch ở viền thông báo tại các khung 408–419. Riêng khung 408 có 577 pixel lệch, tối đa 6/255, trước khi nén H.264.

Giữ SVG của ảnh bìa. Ở thông báo, thay `box-shadow:0 4px 13px #15183656` bằng `box-shadow:0 2px 0 #15183656`. Dùng `will-change:transform` có chọn lọc trên `#covers,#detail,#added,#mouse`. Hai lượt thu mới trùng cả 420 ảnh JPEG. Hai lần dựng độc lập qua CLI production cũng trùng byte và trùng 420/420 khung sau giải mã. Các hash MP4 bắt đầu bằng `76b38dc53c9f` với Orbit và `a3cc33e4aee5` với ISS trên máy thử. Đây là kết quả của các mẫu đã sửa, không phải cam kết lặp byte cho mọi HTML. Không rải `will-change` lên mọi phần tử. Tắt hẳn luồng compositing làm Chrome thử nghiệm kẹt ở khung 0. Không dùng cách đó để ổn định renderer.

Nếu đường SVG chỉ tịnh tiến, thử giữ nguyên nét và dịch cả lớp bằng CSS `translate3d` theo tọa độ lẻ. Trên một bản thử riêng của cảnh máy băng, khi cập nhật `transform` của nhóm SVG theo khung, hai lượt thu lệch một ảnh JPEG ở nét cong. Dịch lớp chứa SVG với `will-change: transform` cho hai lượt khớp 1.026/1.026 JPEG và cùng SHA-256 sau khi xuất hình. Kiểm cả biên cắt, vị trí và độ nét vì cách này có thể đổi cách khử răng cưa. Bản thử không thay thế hình đã duyệt.

**Khi bản hình đã duyệt cần giữ nguyên.** Với cảnh máy băng 1080 × 1080, 60 fps, một lần dựng lặp từ cùng nguồn đã bị `--expect-sha256` chặn. Hãy giữ nguyên `picture.mp4`, `picture.receipt.json`, `hf/` và `hf-proof/` của lần duyệt. Nếu chỉ phối lại tiếng, dùng luồng hình đã ghim khi cue và profile vẫn khớp rồi kiểm lại master. Khi cần thay đổi hình, dựng vào thư mục mới và duyệt lại đúng hash. Không thay hash mong đợi bằng hash vừa bị từ chối.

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

Bản nghe dùng MP3 stereo 48 kHz trong MP4 cho VS Code/Electron thiếu AAC. Trên VS Code 1.151.1 ở máy thử, WebView phát trọn bản MP3 ở tốc độ 1×, giải mã được cả hai kênh. Cùng hình từ master vẫn hiện nhưng WebView không giải mã được tiếng AAC. Kiểm tiếng master bằng trình phát có AAC hoặc giải mã trực tiếp trước khi kết luận thiếu tiếng. Kiểm phát 1× từ đầu, không chỉ kéo thanh thời gian. Ghi riêng khung rớt của trình phát và khung trùng trong luồng mã hóa. Nếu máy không giải mã đều, thử bản nghe nhẹ hơn, giữ FPS, cue và đối chiếu PCM. Không thêm bản nghe vào manifest. Bản nội bộ là master H.264 + AAC, vi.srt rời nếu có. Dùng `studio.py verify` và `gate` hiện hành trên thư mục biến thể đã giao.

## 6. Ranh giới offline và hồi quy

- Chỉ chạy HTML/JS tin cậy đã đọc. [Bộ lọc](hyperframes.py) kiểm cả cây `hf/` trước khi mở Node. Không đặt thư mục ẩn, cache, cấu hình cá nhân, junction hay symlink bên trong. Dùng đường dẫn tương đối đi xuống. HTML, CSS, JS, SVG và JSON tham chiếu URL ngoài, file thiếu trong thuộc tính tĩnh, đường dẫn tuyệt đối hay vượt thư mục sẽ bị từ chối. Namespace SVG chuẩn là định danh. Không tải từ CDN kể cả khi đã có bản sao trong cache.
- [Preload](hyperframes-offline.cjs) chặn fetch và kết nối Node ra ngoài loopback. Chrome dùng proxy cục bộ không phục vụ mạng, chặn phân giải host ngoài, tắt cập nhật nền và ghi log kiểm yêu cầu. Mỗi lệnh chỉ làm việc trên bản sao các tệp đã duyệt. Có kiểm soát nhiều lớp nhưng đây không phải sandbox chạy mã lạ. Hạn chế JS dựng URL động, không đặt secret hay tệp không dùng trong composition. Thiếu bằng chứng trình duyệt hoặc phát hiện yêu cầu mạng ngoài trong log thì dừng.
- Chạy từ gốc repo `python -B -m unittest discover -s v2 -p "test_*.py" -v`. [Test mới](test_hyperframes.py) mô phỏng CLI tùy chọn, dùng FFmpeg và gate thật trên dữ liệu tạm. Không đòi người dùng Pillow cài HyperFrames. Kiểm riêng renderer thực sau khi cài hoặc đổi máy.
