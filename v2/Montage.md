# Dựng từ tư liệu quay thật · V0.2.1

[Dùng chung với studio](README.md#method) khi có nhiều bản gốc phải tìm, cắt, đổi góc hoặc dựng theo lời. Nếu đã có một bản hình đúng brief, nhập `picture` trực tiếp. Khi chỉ cần một đoạn cùng FPS, có thể dùng `excerpt` của studio mà không phải lập chỉ mục. Phần tìm theo nghĩa, thu thoại và lớp chữ đều tùy nhu cầu.

## 1. Chuẩn bị

Dùng Python 3.11 x64, FFmpeg và ffprobe trên PATH có libx264. Môi trường kiểm trên Windows dùng FFmpeg 8.0.1, OpenCV 4.6.0.66, NumPy 1.26.4, Pillow 12.2.0 và SciPy 1.15.3. Dùng lại môi trường video hiện có hoặc tạo riêng dưới `runs/`. Chạy PowerShell từ gốc repo và dừng nếu lệnh native trả mã khác 0.

```powershell
$repo = (Get-Location).Path
$v = Join-Path $repo 'v2'
$env:PYTHONPATH = $v
$env:PYTHONUTF8 = '1'
$search = Join-Path $v 'montage_search.py'
$edit = Join-Path $v 'montage.py'
$studio = Join-Path $v 'studio.py'
$work = Join-Path $repo 'runs/v2/film-moi'
$py = (Get-Command python.exe).Source
# Chỉ khi chưa có môi trường video
& $py -m venv runs/montage/venv
$py = Join-Path $repo 'runs/montage/venv/Scripts/python.exe'
& $py -m pip install numpy==1.26.4 opencv-python==4.6.0.66 Pillow==12.2.0 scipy==1.15.3
ffmpeg -version
ffprobe -version
```

Chỉ cần hai thư viện tiếp theo khi lập chỉ mục vector hoặc tìm bằng chữ. Dùng `install --fetch` một lần khi có mạng. Khi có bộ tệp đã tải đúng cấu trúc, dùng `install --fetch --from-dir D:\models\siglip2` thay cho tải qua mạng. Tùy chọn thư mục không tự chuyển sang mạng nếu thiếu tệp.

```powershell
& $py -m pip install onnxruntime==1.23.2 tokenizers==0.22.2
& $py -B $search install --fetch
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
& $py -B $search install
```

[Khóa](montage-lock.json) ghi revision, SHA-256 và số byte của tám tệp [SigLIP 2 Base 224 ONNX](https://huggingface.co/onnx-community/siglip2-base-patch16-224-ONNX/tree/dedd1e35000301332db9d8d769b3c0f9d5af72ad) FP32, Apache-2.0. Dành khoảng 1,54 GB cho `runs/montage/siglip2-fp32/`. Sau khi chuẩn bị, `install` không cờ chỉ xác minh. `index` và `search` kiểm lại khóa, dùng CPU và đường dẫn local. Không có khóa API. Tách cảnh, dựng, giao và kiểm lại không nạp ONNX. Mã dựng độc lập trong repo, không phụ thuộc OpenMontage. Ghi quyền từng video, đồ họa, font, giọng và bản nhạc riêng.

## 2. Kho và nguồn

```powershell
New-Item -ItemType Directory -Path "$work/library/raw","$work/r1","$work/r2"
Set-Location -LiteralPath "$work/library"
```

Đặt bản gốc vào `raw/`. Mỗi `raw/ten.mp4` có `raw/ten.mp4.json`. [Hợp đồng nguồn](README.md#sources) áp dụng ở đây. Dùng `Get-FileHash -Algorithm SHA256 -LiteralPath raw/ten.mp4` và so với biên bản lấy nguồn. Ghi thời gian có múi giờ, nguồn, đơn vị phát hành, phiên bản, mã băm và quan sát xác minh. Mẫu dưới đây để trống phần phải điền. Chỉ đặt `PASS` và `VERIFIED` sau khi đã xác minh danh tính và đúng nội dung. Dùng `channel: user` cho tệp người dùng chỉ định. Chưa rõ giấy phép ghi `UNKNOWN` khi làm nội bộ. Loại bỏ URL chứa khóa, cookie và dữ liệu riêng.

```json
{
  "source": "", "publisher": "", "entity": "", "edition": "",
  "acquiredAt": "", "sha256": "", "kind": "video", "origin": "original",
  "channel": "external", "allowed": ["excerpt"], "license": "UNKNOWN",
  "scope": ["internal"], "credit": "", "rightsEvidence": "",
  "verdict": "BLOCKED", "evidenceLevel": "NOT_TESTED"
}
```

```powershell
& $py -B $search ingest raw --window 15
# Các cách thay thế khi có hòa tan hoặc máy lia nhanh
& $py -B $search ingest raw --window 8 --windows-only
& $py -B $search ingest raw --cuts boundaries.json --window 15
```

Chọn một cách. OpenCV so thay đổi màu và độ lệch từng khung với chuyển động gần đó, giảm đề xuất liền kề trong khoảng 0,55 giây. Đây là gợi ý cắt cứng. Hòa tan thường không có bước nhảy. `--window` là **độ dài tối đa tính bằng giây**, chia cân lại trong từng đoạn để tránh phần dư quá ngắn. `--windows-only` bỏ dò cắt. Ví dụ `{"raw/ten.mp4":[90,201]}` thay toàn bộ điểm dò cho riêng tệp đó bằng hai biên tuyệt đối tính từ khung 0. Biên phải tăng, nằm trong nguồn và không kèm khung đầu/cuối. Danh sách rỗng giữ nguyên cảnh. Nếu kết hợp, cửa sổ vẫn áp dụng sau mốc tay. Xem lại đầu, giữa và cuối đoạn chọn trên bản gốc, tránh chèn title nguồn hoặc cắt ngang hòa tan.

`corpus.json` chứa thông tin gốc, FPS hữu tỉ, PTS đầu, cắt, khoảng [đầu, cuối) và các ảnh đại diện có hash ở khoảng ¼, ½, ¾. ID lấy theo SHA-256 của video và khoảng hình. Để một bản mỗi nguồn, tránh nhiều bản giống byte khác lời dẫn. Khi đổi tệp, hồ sơ hoặc biên, chạy ingest và index lại. Không dùng crop hoặc tốc độ để biến một tư liệu khác thành đúng đối tượng.

## 3. Tìm và chọn

```powershell
& $py -B $search index
& $py -B $search search "tàu lặn rọi đèn" "blue underwater vehicle" --limit 6
# Tùy chọn sau khi đã chú thích qua kiểm hình
& $py -B $search search "cá trên mỏm đá" "anglerfish on rock" --tags tags.json
```

`embeddings.npy` lưu vector đã chuẩn hóa từ các ảnh của đoạn. `index.json` ghim kho, khóa và hash vector. Không tải pickle. `tags.json` ánh xạ ID sang một chuỗi mô tả quan sát được, có thể gồm cả hai ngôn ngữ. Nếu có từ trùng, xếp lại bằng 70% điểm tương đồng ảnh và 30% điểm từ đơn/cặp từ theo độ hiếm sau chuẩn hóa. `candidates.json` giữ hợp của hai danh sách, gồm `rank`, `visualRank`, điểm cosine, vị trí ảnh và liên kết nguồn. Điểm không phải xác suất đúng. Tệp kết quả được thay sau mỗi lệnh, lưu bản dùng để ra quyết định. Tránh dùng chính tag làm bộ đo độc lập.

Khi lập chỉ mục, công cụ đối chiếu tệp gốc và thông tin nguồn đi kèm với `corpus.json`. Khi tìm, công cụ kiểm lại hồ sơ, tệp và ảnh của các ứng viên trả về. `plan` đối chiếu lại trước khi sao bản gốc. Đổi nguồn, mã băm hoặc thông tin nhận dạng thì nhập và lập chỉ mục lại trước khi duyệt.

Không có bước tự động chọn hạng nhất. Đọc biên bản gốc, so đặc điểm và chuyển động trên đoạn thật, ghi `review.finding`. Nếu không có ứng viên phù hợp, tiếp tục tìm hoặc ghi BLOCKED cho yêu cầu phụ thuộc. Không sinh ảnh thế chỗ.

## 4. Duyệt đoạn, đặt biên và dựng nhanh

Khi lời quyết định nhịp, thu theo [VieNeu](VieNeu.md) và nghe trước. Chốt thời điểm bằng mẫu PCM của WAV 48 kHz. Tính khung từ biên tuyệt đối bằng `tick(Q(sample,48000), fps)`. Không cộng dồn số giây thập phân đã làm tròn. Chọn khoảng tương ứng và dành đủ thời gian cho nhịp thở.

Tạo `r1/decisions.json`. Thay các ID, biên, nhận xét và quyết định mẫu sau khi kiểm từng đoạn. Mỗi `src` là **[in, out) tính bằng khung tuyệt đối của bản gốc**, không phải vị trí tương đối với ứng viên. Ghi thêm câu tìm và thứ hạng vào `review` nếu cần truy vết. Dùng chuỗi hữu tỉ cho FPS.

```json
{
  "width": 1280, "height": 720, "fps": "30000/1001",
  "shots": [
    {
      "clip": "ID-1", "src": [120, 210], "framing": "fill",
      "traits": "Tàu lặn nằm bên trái vùng sáng",
      "review": {"verdict": "BLOCKED", "evidenceLevel": "NOT_TESTED", "finding": ""}
    },
    {
      "clip": "ID-2", "src": [450, 570], "framing": "fill",
      "transition": {"kind": "crossfade", "frames": 8},
      "traits": "Thấy cả vây và mắt, không có chú thích gốc",
      "review": {"verdict": "BLOCKED", "evidenceLevel": "NOT_TESTED", "finding": ""}
    }
  ]
}
```

- Dùng kích thước chẵn, chẳng hạn 1280×720, 720×1280 hoặc 1080×1080. `crop: [x,y,w,h]` tùy chọn, tọa độ và kích thước chẵn trên bản gốc. Sau đó `fill` cắt giữa cho tràn khung, `fit` giữ trọn hình và thêm nền nếu khác tỉ lệ. Kiểm crop có làm mất đặc điểm bắt buộc hay không.
- Mặc định `transition` là `{"kind":"cut"}`. Hòa hình nằm **đầu cảnh sau**, trừ đúng số khung giao khỏi tổng, trọng số hình mới ở khung j tính từ 0 là (j+1)/(d+1) với d là độ dài giao. Mỗi cảnh cần ít nhất một khung riêng. Timeline tách đoạn giao thành một shot có hai nguồn bắt buộc.
- Cùng FPS dùng `native`. Khi khác FPS khai `"retime":"nearest"` trên cảnh đó. Với S là FPS nguồn, D là FPS đích, số khung sau đổi là `tick((out-in)/S,D)` theo số hữu tỉ. Khung đích cục bộ j ánh xạ vào `min(out-1, in+floor((j+1/2)*S/D))`. Lặp hoặc bỏ mẫu theo tâm khung, không tăng tốc lời, không nội suy. Xem lại đặc biệt cảnh lia và hành động nhanh.
- Cần video CFR, PTS liên tục, pixel vuông, SDR, không xoay hay quét xen kẽ. Nguồn VFR, HDR hoặc mốc gián đoạn cần chuẩn hóa và duyệt lại theo hợp đồng nguồn. Không gắn nhãn bản dẫn xuất thành bản gốc. Module nhận bản gốc đã xác minh, chưa hỗ trợ tự chứng minh chuỗi chuyển đổi VFR/HDR. Đối với YUV, dùng ma trận màu ghi trong nguồn, nếu thiếu thì chọn 709 từ 720 dòng trở lên và 601 bên dưới, mặc định dải giới hạn. Đầu ra H.264 yuv420p BT.709. Chưa phải quy trình hiệu chỉnh màu chuyên dụng.

```powershell
Set-Location -LiteralPath "$work/r1"
& $py -B $edit plan ../library decisions.json
& $py -B $edit render --cache ../segments
```

`plan` sao bản gốc đã dùng vào `media/` và lập `edl.json` gồm nguồn, SHA-256, khoảng ứng viên, profile, quyết định, biến đổi và dấu xác nhận lựa chọn. Đọc EDL và `montage.receipt.json`. Biên đầu ra của từng đoạn nằm ở `parts[].frames`. Lệnh `render` không lấy âm gốc. Nếu brief cần tiếng hiện trường, khai tiếng như nguồn riêng và kiểm mẫu trên master.

Để sửa, tạo `r2/change.json` chỉ chứa **một** đối tượng như một phần tử `shots` đã duyệt. Dùng thư viện và thư mục cache cũ. Nếu có lớp tiêu đề, chép cùng tệp ghim và nguồn của nó vào đúng đường dẫn tương đối trong R2. Dùng số thứ tự cảnh nguồn từ 1, không đếm phần hòa hình. Ví dụ thay cảnh 2.

```powershell
Set-Location -LiteralPath "$work/r2"
& $py -B $edit plan ../library change.json --base ../r1/edl.json --replace 2
& $py -B $edit render --cache ../segments
```

Nếu đổi thư viện, profile hoặc lớp tiêu đề, lập kế hoạch mới đầy đủ. Khi đổi cảnh, xem lại khung đầu, giữa, cuối và viết phiếu `review` mới cho lựa chọn này. Để `plan` sinh mã đối chiếu `selection`. Phiếu có mã của đoạn khác sẽ bị từ chối. Không sao lại verdict cũ rồi bỏ mã.

Cache nhận diện đoạn qua hash nguồn, biên, hình học, tốc độ, phiên bản dựng, cả hai nguồn khi hòa hình, hash và vị trí của lớp chữ nếu có. Các đoạn dựng độc lập không có B-frame. Kiểm lại cấu trúc biên bản cache và SHA-256 từng đoạn rồi nối bằng stream copy. Đoạn bị hỏng hoặc có biên bản bị ghi dở sẽ được dựng lại. Nếu chính tư liệu gốc thay đổi, hệ thống dừng và yêu cầu xác minh lại. Thay một cảnh có thể làm mất cache của phần giao hoặc các đoạn dịch mốc chữ. Thay toàn bộ tệp lớp chữ sẽ làm các đoạn liên quan dựng lại. Cache là dữ liệu có thể tái tạo, không phải nguồn tham chiếu khi kiểm.

<a id="overlay"></a>
## 5. Ghép lớp chữ HyperFrames lên tư liệu tràn khung

Giữ `fill` cho hình, chọn góc không che đặc điểm bắt buộc. Trong `r1/title/` dựng [HyperFrames 0.10.63](HyperFrames.md) riêng bằng `plan.json`, `hf/index.html` và các tệp đã khóa. Vùng đích rộng w, cao h thì canvas lớp chữ rộng w và cao **2h**. Nửa trên là hình màu, nửa dưới là mặt nạ xám cùng tọa độ, trắng đục hoàn toàn và đen trong suốt. Dùng vùng sáng mềm riêng cho nền chữ, giữ chữ rõ trong lớp màu. Bản lớp phải là MP4 hình câm H.264 có đúng số khung sau khi trừ phần hòa. Đặt `sync: ordinal` chỉ khi chủ động khớp **từng số thứ tự**. Ví dụ 483 hình chữ ở 30 fps ghép vào 483 hình ở 30000/1001, thời gian cuối do EDL quyết định.

Chạy kiểm, chụp, xem ảnh và render trước khi lập EDL. Ví dụ thực hiện từ `r1/` trong script chuẩn bị của job. `brief` ở đây là plan đầu vào của `montage.bind`, có prompt, goal, choice và thông tin job. `decisions` là nội dung quyết định ở bước 4.

```python
import os
from pathlib import Path
import hyperframes
from contracts import read, save, sha

job = Path.cwd()
try:
    os.chdir('title')
    layer = hyperframes.bind(read('plan.json'))
finally:
    os.chdir(job)
name = 'title/picture.mp4'
metadata = {'title/'+k: v for k, v in layer['rights'].items()}
brief.setdefault('rights', {}).update(metadata)
brief.setdefault('visual', []).extend('title/'+f for f in layer['visual'])
brief['visual'].append('title/plan.json')
decisions['overlay'] = dict(file=name, sha256=sha(name), provenance=metadata[name],
    box=[0, 548, 640, 172], sync='ordinal', reason='Nhãn phía dưới trái, ngoài mắt và vây')
save('decisions.json', decisions)
save('plan.json', brief)
```

Ghi nhận `layer['attempts'][0]` trong plan khi cần bằng chứng engine lớp chữ. Đổi `sample` thành `title/picture.mp4` và `shots` thành các ID tương ứng sau khi chia khoảng giao. Giữ `picture.receipt.json` và nguồn HF. Trong `sound.score` khai chính xác tệp đã tự viết như `title/plan.json`, `title/hf/index.html` và `title/hf/index.motion.json` nếu có. Khai nguồn độc lập cho mọi tệp nhập khác. Không dùng `hyperframes.bind` trên chính plan đã có picture Montage. Tệp ghép hoàn chỉnh vẫn là `picture.mp4` câm ở gốc job.

### Đối chiếu khi có chữ

- Trên trích đoạn cùng FPS trực tiếp, `exclude: [[x,y,w,h], ...]` tính theo pixel **tuyệt đối trên master**. Chỉ dùng với video, 1–4 hình chữ nhật nằm hẳn trong `box`, tổng diện tích kể cả phần chồng không quá 25%. Giữ vùng nhỏ nhất đủ bao chữ trong khoảng. Lớp thay vị trí cần chia khoảng hoặc chọn phương án chứng minh khác. Kiểm nội dung chữ bằng mắt.
- Với Montage, `bind` lập vùng từ giao của lớp chữ với hình thật. QA giải mã tuần tự từ đầu từng bản gốc, tái tạo cảnh và hình hòa, kiểm hash khung trước nén, đối chiếu pixel còn thấy **và** cả hình có lớp chữ. So khoảng thuần với cả cửa sổ ±1 khung nguồn nếu có đủ mẫu. Đoạn giao được chứng minh bằng tái dựng hai nguồn và trọng số. Một lớp chữ tùy ý không khai trong EDL không phải ngoại lệ tự động.
- Tương quan tối thiểu 0,96, sai số tuyệt đối trung bình tối đa 10, tỉ lệ pixel lệch hơn 72 ở ít nhất một kênh dưới 1%. Chi phí bình phương toàn khoảng ở mốc đã khai phải thấp hơn mốc lân cận hợp lệ. Nếu vùng nhìn thấy hoàn toàn tĩnh hoặc lặp y hệt khiến chi phí bằng nhau, không chứng minh được thời điểm. Chọn đoạn khác thay vì bỏ phép kiểm. Các điều kiện này không thay thế việc duyệt nhận dạng, màu, bố cục hay lời kể.

## 6. Từ bản hình đến gói nội bộ

Dùng `montage.bind` **sau** khi có EDL và bản dựng. Hàm kiểm lại hash và profile, ghép quyền gốc từng tệp, biên shot, các lần bắt buộc đối chiếu và bằng chứng engine. Plan đầu vào không khai engine, picture hoặc shotAssets thứ hai. Nếu cung cấp sẵn seconds và cuts thì phải khớp biên EDL. Thêm các yêu cầu sáng tạo riêng khi brief có yêu cầu. Điền storyboard và ghi nhận kỹ thuật đã chọn.

Ví dụ `score.py` khi job đã có `plan.json`, WAV, `voice.json` và phiếu nghe. Thêm các tệp title thực sự tự viết vào `authored` nếu dùng lớp chữ. Không khai lại tệp metadata đã ghi trong `rights`. Kiểm lại nhạc, tiếng gốc của cảnh và SRT theo brief.

```python
from contracts import read
import montage, sound

p = montage.bind(read('plan.json'))
authored = {n: 'support' for n in ['plan.json', 'score.py', 'lines.json', 'listening.json']}
sound.score(p, creator='Ban dựng nội bộ', authored=authored, captions='sidecar')
```

Đối với phim câm, dùng `save('settings.json', montage.bind(plan))` sau khi khai đủ nguồn. Xem [quy trình chung](../AGENTS.md) cho nội dung cần ghi trong các phiếu duyệt. Mỗi lần đổi hình, âm thanh hoặc nguồn là một revision mới.

```powershell
& $py -B score.py
& $py -B $studio preview
# Xem preview.jpg, đối chiếu nguồn, nghe mix và điền preview-review.json
& $py -B $studio approve
& $py -B $studio render
& $py -B $studio qa
# Đọc technical.json, xem từng shot từ master và nghe toàn bộ âm thanh
Copy-Item -LiteralPath review-form.json -Destination observations.json
# Ghi verdict, evidenceLevel, finding và đúng frame đã xem cho từng tiêu chí
& $py -B $studio review
& $py -B $studio gate
& $py -B "$v/audio_preview.py" master.mp4 --out "$work/outputs/film-r1-vscode.mp4"
Copy-Item -LiteralPath vi.srt -Destination "$work/outputs/film-r1-vscode.srt"
```

Để giao nội bộ trong `runs/` và giữ kho `v2/jobs/` nguyên trạng, dùng thư mục đích **mới**. Kiểm bản sao các công cụ của nháp khớp workspace trước khi gọi. `deliver` tự chạy lại gate trên bản làm việc và gói đã sao. `verify` chỉ đối chiếu kiểm kê.

```powershell
$publish = Join-Path $work 'publisher-r1'
if (Test-Path -LiteralPath $publish) { throw 'Chọn đích mới' }
Copy-Item -LiteralPath tools -Destination $publish -Recurse
foreach ($file in Get-ChildItem -LiteralPath $publish -File -Filter '*.py') {
    $upstream = Join-Path $v $file.Name
    if ((Get-FileHash -LiteralPath $upstream).Hash -ne (Get-FileHash -LiteralPath $file.FullName).Hash) {
        throw "Công cụ đã đổi $($file.Name)"
    }
}
& $py -B "$publish/studio.py" deliver film-r1
Set-Location -LiteralPath "$publish/jobs/film-r1/revisions/r1/variants/main"
& $py -B $studio verify
```

Gói chứa bản gốc đã dùng, EDL, biên bản dựng, bản hình, settings, âm thanh và công cụ đối chiếu. Không đưa kho tìm kiếm, model, cache, hồ sơ riêng hay thông tin đăng nhập vào gói. Duyệt lại dùng tệp đã ghim và môi trường giải mã tương thích. Khi đổi FFmpeg, bộ giải mã hoặc OpenCV, kết quả kiểm hash trước nén có thể khác. Cần khôi phục đúng bộ công cụ hoặc tạo revision mới và kiểm lại. Tốc độ sửa bằng cache không bao gồm thời gian chạy QA tuần tự.

## 7. Kiểm thử

Từ gốc repo, chạy `python -B -m unittest discover -s v2 -p "test*.py" -v`. Bộ test dùng video tổng hợp riêng và kiểm khóa mà không tải model. Kiểm thực với model thật cần chạy `index`, `search` và đối chiếu từng đoạn trên bản gốc. Khi đổi cảnh, so cả SHA-256 đoạn cache, hash packet và hash pixel đã giải mã ngoài vùng thay đổi. So riêng luồng âm thanh. Một tệp MP4 đổi hash chưa cho biết cảnh nào đã đổi.

### Mốc kiểm trên máy i7-1165G7

- Chạy CPU, SigLIP 2 FP32, 9 video gốc và 114 đoạn ứng viên. Truy vấn tiếng Việt có trường hợp trả sai loài ở hạng đầu. So cả từ khóa tiếng Anh, kiểm đoạn gốc và dùng tag đã duyệt. Khi phát lại 7 truy vấn thuần và 6 truy vấn kết hợp với mạng bị chặn trong tiến trình, thứ hạng và điểm số trùng bản lưu. Phép đo này chỉ chứng minh tái lập trên cùng kho.
- Phim tư liệu NOAA dài 483 khung ở 1280×720, 30000/1001 fps. Năm cảnh có một đoạn hòa 8 khung, cùng lớp chữ HyperFrames. Lượt nghiệm thu dựng hình từ cache trống trong 19,829 giây. Đổi riêng cảnh thứ hai, giữ biên và lớp chữ, dùng lại 5/6 đoạn trong cache, dựng trong 5,844 giây. Ngoài 72 khung thay đổi, 411 khung trùng cả dữ liệu H.264 và pixel trên master. Tốc độ này không bao gồm lập chỉ mục, chuẩn bị lớp chữ hoặc giải mã lại khi duyệt và giao.
- Kiểm thêm hai video NOAA 1280×720 ở 24000/1001 và 1920×1080 ở 30000/1001. Khung dọc 360×640 tăng từ 24 lên 30 mẫu cho cảnh đầu, dùng lại 6 mẫu. Khung vuông 512×512 giảm từ 30 xuống 24 mẫu cho cảnh sau. Đối chiếu đủ 60 khung dọc và 48 khung vuông. Cả hai lượt qua kiểm nguồn khi đầu con vật sát mép. Sau khi xem ba mốc mỗi cảnh, người dựng dịch vùng cắt về hướng bơi để cải thiện bố cục. Công cụ không tự bám theo chủ thể.
- Sáu trích đoạn thật qua kiểm với mốc đúng. Cả 12 trường hợp khai lệch một khung về hai phía đều bị chặn, gồm hai ca trước đây lọt. Cảnh ít chuyển động cần đủ chi tiết ngoài vùng chữ để xác lập mốc.
- Nên kiểm ở đúng kích thước giao. Mẫu thử tổng hợp có cạnh màu gắt ở 160×90 sau co hình và nén 4:2:0 bị chặn do 1,1042% pixel vượt ngưỡng sai màu. Trường hợp trộn FPS và thay một nguồn của đoạn hòa ở 320×180 qua kiểm. Nếu gặp lỗi, so lại nguồn, biên và chuyển màu ở kích thước đích. Không nới ngưỡng hoặc mở rộng vùng bỏ qua để ép kết quả.
