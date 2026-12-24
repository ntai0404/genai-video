# Workspace · V0.2.1

Đọc [AGENTS](../AGENTS.md), [SPEC V0.2](../.kiro/specs/genai-video-v0-2/design.md) và tám skill chính. Khi brief cần học từ video mẫu, mở thêm [reference-study](skills/reference-study/SKILL.md). Mọi thử nghiệm ở thư mục mới dưới runs/. Đường Python tạo gói nội bộ và không thực hiện công bố.

## Phân vai và bàn giao

[Agents.md](Agents.md) hướng dẫn gọi lẻ và chạy chuỗi [producer](agents/producer.md) → [director](agents/director.md) → [audio](agents/audio.md) khi có tiếng → [visual](agents/visual.md) → [qa-critic](agents/qa-critic.md). Áp dụng [Role Routing](../AGENTS.md#role-routing). Mỗi vai chạy `handoff.py verify` trước khi làm, ghi đầu ra riêng rồi `seal` bằng ID phiên thật. QA ở phiên sạch có thể trả lỗi đích danh bằng `reject`. Mỗi vai có tối đa hai lần nhận lại mặc định.

Job có `handoff.json` đi qua `handoff.py deliver` để kiểm SHA-256 và QA độc lập trước khi gọi Gate và đóng gói nội bộ bằng studio. Gói nằm trong `runs/v2/<job>/delivery/`. Đường `studio.py` trực tiếp bên dưới dành cho các bước sản xuất và job cũ không quản lý bằng sổ. Không tự thêm sổ vào job cũ.

<a id="method"></a>
## Chọn cách làm theo yêu cầu

**Dùng chung** — Ghi brief nguyên văn và mục tiêu, xác minh nguồn, xác định tiêu chí phải đạt, làm storyboard gọn theo nội dung, duyệt nháp trước master, kiểm kỹ thuật rồi duyệt nghệ thuật, gate và lưu gói nội bộ. Một shot được phép. Ghi cách làm đã chọn và lý do loại lựa chọn khác trong choice. So độ trung thực, nhịp, khả năng sửa và chi phí. Trong các cách đã kiểm đủ yêu cầu, bỏ công đoạn thừa, ưu tiên native khi tương đương. Agent ra quyết định thực tế. Hàm route chỉ xếp phương án được cung cấp, extraSteps là số bước phát sinh, không tự phân tích prompt.

| Nhu cầu quan sát được | Phần tùy chọn và cách kiểm |
|---|---|
| Học nhịp, bố cục và ý đồ của một video khác | Đo hình và tiếng cục bộ, xem và nghe, ghi giả thuyết theo cảnh. Chuyển quy luật đã kiểm sang kế hoạch mới qua [Reference](Reference.md). |
| Thao tác, sự kiện hoặc vật có thật | Quay thao tác và lưu trạng thái trước/sau hoặc lấy bản gốc. Kiểm đúng phiên bản, vùng và thời điểm. Dành đủ thời gian để làm theo. |
| Lời dẫn và tranh | Chốt giọng, cách phát âm, khoảng nghỉ, cue và ý từng hình trước khi dựng. Chỉ cần kiểm miệng nếu thấy người nói và có yêu cầu khớp. |
| Chữ, đồ họa, nhịp ngắn hoặc video dọc | Chọn bố cục theo vùng hiển thị, kiểm khả năng đọc trên kích thước đích và thời gian giữ. Không bắt buộc chia nhiều cảnh. |
| Âm thanh là trọng tâm | Nghe cả đoạn từ MP4, so điểm vào ra và kênh với bản ghi. Không thêm giọng hay nhạc nếu không phục vụ brief. |
| Chuyển động diễn xuất hay không gian điện ảnh | Thử đoạn khó nhất trước. So hành động, trọng lượng, ánh sáng, chiều sâu và cắt dựng theo tham chiếu. Ưu tiên footage đúng nội dung khi phù hợp. Ảnh có chuyển động máy không chứng minh diễn xuất. |

**Thử nghiệm** — Sinh hình, sửa các tư thế và nội suy chọn lọc cần so với bản bỏ nội suy tại nét mặt, bàn tay, biên che khuất và chuyển cảnh. Không nội suy xuyên cut. Không gắn RIFE, một model hay GPU vào quy trình chung. Thiếu kiểm bắt buộc ở tốc độ thường thì BLOCKED. Kết quả ở một shot không chứng minh năng lực tổng quát.

### Từ video tham khảo đến storyboard mới

Khi có mẫu để học, [Discover](skills/01-discover/SKILL.md) mở [reference-study](skills/reference-study/SKILL.md). Mọi tệp nghiên cứu ở `runs/reference/<id>/`. Quét toàn tác phẩm bằng `reference.py scan` trước khi soi đoạn. Chỉ miễn quét cho phim ngắn độc lập theo điều kiện trong hướng dẫn. Đọc `VIDEO.md` theo lớp, xem các khung hình, đối chiếu biên và nghe các mốc âm. Chỉ sau khi agent ghi nhận bằng chứng mới có báo cáo `report.html` và kế hoạch `blueprint.json`. [Hướng dẫn CLI](Reference.md) giải thích cách chạy offline, các mốc thời gian, mô tả theo cảnh và điều kiện cách ly.

[Board](skills/03-board/SKILL.md) kiểm `macroEssence`, `requiredAssets` và `feasibilityVerdict` rồi mới thiết kế cảnh. Nếu cần tư liệu gốc mà thiếu bản đã kiểm hoặc xác nhận trích nội bộ, dừng ở BLOCKED và xin phần còn thiếu. Không thay bằng minh họa. Gắn danh sách băm trước preview. Với cảnh trích, dùng `montage.bind` trước `reference.bind`, sau đó `sound.score`. Bản đo, lời chép, ảnh, âm và video mẫu luôn ở ngoài tài sản sản xuất và gói giao. Phép đo không thay cho duyệt nghệ thuật. Chỉ cần phân tích thì dừng sau báo cáo.

### Bốn cách dựng hình

| Khi nào chọn | Đường dựng | Ranh giới cần kiểm |
|---|---|---|
| Pixel art, thao tác vẽ độc lập từng frame, cắt ghép đơn giản | Pillow với `scene.py` và `frame(i,t,w,h)` | Dùng trực tiếp trong studio. Kiểm viền, tỉ lệ, font và mốc cắt. Không cần trình duyệt. |
| HTML/CSS đã có, thích hợp chỉnh nhanh, có `gm.timeline` hoặc `gm.onFrame` | GiveMotion local, xuất MP4 câm rồi nhập `picture` | Xem đối chứng `runs/v2/hyperframes-survey/REPORT.md` nếu còn trên máy. Kiểm bằng chứng renderer, đúng FPS và từng lần dùng nguồn. Không khởi động workflow V0.1 cho job mới. |
| Demo UI/SaaS, SVG dữ liệu, kinetic typography, chồng hình tư liệu, 3D hoặc cần kiểm theo selector | [HyperFrames 0.10.63](HyperFrames.md) qua [hyperframes.py](hyperframes.py) → `picture.mp4` | 2D dùng phần mềm một worker. WebGL thử `--browser-gpu` và kiểm log thực. Chụp phóng to, xem lúc chuyển động, đọc các cảnh báo, so với master. |
| Tìm cảnh thực, dựng tư liệu theo lời và thay một góc quay | [Montage/EDL](Montage.md) qua [montage_search.py](montage_search.py) và [montage.py](montage.py) → `picture.mp4` | Tách cảnh, kiểm mốc, duyệt tư liệu bằng mắt. SigLIP 2 FP32 offline hỗ trợ tìm tiếng Việt và Anh khi cần. Có thể ghép chữ HyperFrames lên video tràn khung. So từ tệp gốc, kiểm cả hai nguồn khi hòa hình. |

Bốn cách này là lựa chọn cho từng brief. Editor phù hợp khác vẫn nhập qua cùng hợp đồng. Không suy từ WebGL hình học ra khả năng diễn hoạt nhân vật. Với HyperFrames, chạy `lint`, `check`, `motion` nếu có ý đồ khai báo, `snapshot --at 1 --zoom '#title'`, rồi `render`. Dùng `hyperframes.bind(plan)` trước khi phối tiếng. Giữ `picture.receipt.json`, nguồn và quyền của từng tệp. Xem chi tiết trong [hướng dẫn cài và dựng offline](HyperFrames.md).

### Đầu vào cho studio.py

- Chọn một đầu vào dựng. Dùng `scene.py` trả frame PIL hoặc khai `"picture":"picture.mp4","visual":["picture.mp4"]`, thêm các tài nguyên thực dùng vào visual/shotAssets và rights. Với picture, bỏ scene.py. Xuất từ editor tùy chọn một luồng hình H.264 MP4 câm yuv420p, pixel vuông, đúng kích thước, CFR bắt đầu 0 và đúng số frame. Studio giải mã nháp, sao chép luồng hình vào master và so hash luồng. Lưu bản gốc yêu cầu riêng để đối chiếu, kể cả khi đã xuất hình. Không đổi profile ngầm.
- Bỏ engine nếu chỉ cần ghi công cụ mà studio quan sát được. Khi khai engine hoặc engines theo shot, ngoài công cụ tích hợp phải có một attempt đã kiểm với kind cùng tên, version, reason, calls dương, shots chứa ID, sample ảnh/video thuộc shot và sha256 khớp. Dùng `attempt(...)` sau khi thực chạy, gắn hash và shots. Mọi attempt PASS do agent khai phải có sample đã ghim trong assets. Nhật ký phân biệt studio và operator. Đối chiếu lệnh, nguồn, kết quả và điền engine:sN. Hash chỉ xác nhận mẫu, không chứng minh ai đã tạo.
- Ghi language và lựa chọn âm thanh. `audio:false` bỏ bước làm tiếng. Nếu có, dùng PCM WAV 48 kHz nguyên 16/24/32 bit cho mix.wav, channels 1 hoặc 2, AAC, chỉ khai stems thực có. Với bản phối sẵn dùng stems rỗng. Ghi syncMs, lufs và truePeakMax. So khớp mẫu từng kênh master với mix. Nguồn stereo sang stereo còn so từng kênh gốc theo cửa sổ. Đường so mono dùng khi một bên mono. Với thoại mono, [sound.score và sound.mix](VieNeu.md) hỗ trợ chỉ lời, nhạc, hiệu ứng và cue phản ứng tùy chọn. Chỉ tạo stem thực sự dùng.
- Bỏ subtitles khi không cần. SRT rời dùng `{"mode":"sidecar","path":"en.srt"}` hoặc đường dẫn SRT tương ứng. Gắn chữ dùng burned và font.json có path, sha256, vẽ và xem lại trên master. Kiểu cũ dùng vi.srt và Arial Bold. Gắn captionOnly=true cho cue chữ không có take trong job có cả lời. Luôn so nguyên văn, thời điểm và độ dễ đọc.
- Chỉ đặt minimumKbps khi brief yêu cầu. Đánh dấu đoạn giữ bằng `"intent":{"static":[[24,72]]}` theo biên frame nửa mở và ghi lý do trong storyboard. true dành cho hình tĩnh toàn clip có chủ đích. Vẫn xem chuyển động thật, phân biệt biến thiên nén, nền và chủ thể.
- Lệnh và điều kiện nghiệm thu trong [AGENTS](../AGENTS.md). Chạy `python -B v2/test_production.py` để kiểm đường nhập, giữ hình, kênh, phụ đề, công cụ và lựa chọn. Gói cũ còn giá trị kiểm kê. Sau thay đổi công cụ cần duyệt lại từ nháp trên revision riêng.

### Ví dụ nhập hình đã dựng

Đây là một phần settings.json cho nguồn hình đã ghép. Thay kích thước, biên, mục tiêu và định danh theo brief. Bổ sung prompt, goal, choice, required, grounding, rights và storyboard như [hướng dẫn vận hành](../AGENTS.md). Nếu hình chứa đối tượng xác thực, khai cả nguồn thực kèm vùng, mốc và phép đối chiếu. Không gắn creative cho toàn bộ clip để bỏ qua nguồn.

```json
{
  "width": 1280, "height": 720, "fps": "25", "seconds": "6",
  "picture": "picture.mp4", "visual": ["picture.mp4"],
  "cuts": [0, 50, 150], "inspect": [25, 49, 50, 101],
  "shotAssets": {"s1": ["picture.mp4"], "s2": ["picture.mp4"]},
  "language": "vi", "audio": false
}
```

Khi có sẵn bản phối stereo, thêm mix.wav vào additional, rights và các shot liên quan. Đặt audio thành `{"codec":"aac","channels":2,"rate":48000,"stems":[],"syncMs":20,"lufs":[-32,-12],"truePeakMax":-1}` nếu đúng tiêu chí của job. Khi tách stem, thêm tên không có đuôi vào stems và khai các WAV. Khi cần lời riêng, gọi đường chỉ giọng theo AGENTS. Không thêm cue miệng hay vai diễn vào lời thuyết minh ngoài hình.

### Kinh nghiệm chọn kỹ thuật

- Thao tác có giao diện thật nên giữ vùng quay sạch và đặt chỉ dẫn ngoài vùng đo. Ghi thời điểm thao tác, trạng thái đầu và kết quả. So trực tiếp thay đổi ở ranh giới. Với đồ họa đơn giản, có thể dùng một cảnh và nhìn lại ở kích thước hiển thị đích.
- Khi cần chuyển động camera hoặc vật lý chân thực, xem trước nguồn quay phù hợp với địa điểm, thời gian và góc nhìn. Chọn đoạn theo đỉnh hành động và điểm vào nhạc, giữ mặt phẳng nguồn nếu phải đối chiếu toàn khung. Kiểm ở kích thước gốc và khi phát lại. Nếu không có nguồn phù hợp với kịch bản hư cấu, ghi nhận khoảng trống về diễn xuất và chuyển động trước khi hứa chất lượng.
- Với hình vẽ chuyển động, thử tư thế chạm đất, che khuất hoặc tiếp xúc khó nhất. Ưu tiên thay tư thế gốc khi tay ra khỏi khung hay hình học sai. Có thể tách chuyển động thành nhiều góc, giữ chủ thể trong khuôn và cắt theo hướng nhìn. Khi có nội suy, xem cả cặp hình gốc lẫn khung giữa, bỏ hình ma và kiểm hướng sáng ở cú cắt. [Đợt kiểm tra thực tế](PRODUCTION-CHECK.md) ghi rõ giới hạn và chi phí. Không dùng kết quả này làm điều kiện cho brief khác.

<a id="sources"></a>
## Chốt nguồn và sử dụng trên master

1. Người dựng giữ prompt và phân rã thành các lần dùng có ID duy nhất. Với sản phẩm, sự kiện, trích dẫn hoặc bản ghi xác định được, mặc định phải truy nguồn trước khi chọn phương pháp sáng tạo. Ghi rõ phiên bản, thời điểm, chi tiết phải giữ, phần được sửa và thông tin quyền đã biết. Xử lý từng thành phần riêng.
2. Agent tìm bằng công cụ sẵn có. Kiểm nguồn chính chủ, ghi chủ sở hữu và giấy phép khi biết. So phiên bản qua dữ liệu độc lập, mở tệp thật, kiểm hình, nghe tiếng, đọc ngữ cảnh. Truy xuất bằng công cụ phù hợp hoặc `python -B v2/grounding.py image URL_OR_LOCAL_PATH NEW_PATH [SHA256]`. Đổi image thành text, audio, video tùy nội dung. Chỉ truyền URL HTTPS công khai đã duyệt, không query, thông tin đăng nhập hoặc redirect. Với nguồn khác, dùng công cụ được phép rồi nhập file local. Kiểm soát kích thước, định dạng và độ tin cậy trước khi mở. Công cụ không sandbox. HTML không được coi là media. Với trang tài liệu chỉ lấy trích đoạn được phép, ghi mã nguồn, đoạn và SHA trang. Digest và decode thành công vẫn trả clearance NOT_TESTED.
3. Chỉ dùng đúng tài nguyên đã kiểm. Thiếu nguồn, sai định danh hoặc không có phép kiểm phù hợp thì thử cách hợp lệ khác hoặc BLOCKED. Không vẽ lại, sinh ảnh, thay tiếng, đổi đoạn hoặc bỏ chi tiết bắt buộc. Tệp được gửi đến có thể là ảnh sinh. Bản thử nội bộ tiếp tục khi chưa rõ giấy phép. Không yêu cầu giấy phép như điều kiện render. Tách quyết định công bố ra khỏi việc xác minh danh tính. Không lưu secret, URL tạm hoặc tệp ngoài phạm vi. Chỉ xuất gói nội bộ.
4. Agent khai trong settings.json trước preview. Ví dụ chạy thật ở [media_check.py](media_check.py), ví dụ tối thiểu ở [test_support.py](test_support.py). Các quyền giả lập và duyệt tự động của unit test chỉ dành cho test.

| Trường | Nội dung schema 2 |
|---|---|
| required, acceptance | Danh sách ID bắt buộc, mặc định acceptance dùng required. Mỗi lần dùng ở shot hoặc đoạn khác cần ID riêng. |
| visual, additional, shotAssets | Tệp trong job, kể cả scene.py, mix, stem, take, SRT và font.json khi dùng. Gán từng s1, s2… danh sách đúng đầu vào. Khai assets trên layer. |
| rights theo đường dẫn | sha256, kind (text, image, video, audio, support), channel (user, external, local, session), origin (original, authored, generated, derived), entity, edition, publisher, source (URL sạch hoặc ID, thêm locatorId cho nguồn external ngoài HTTPS), acquiredAt ISO có múi giờ. |
| Xác minh nguồn bắt buộc | verdict PASS và evidenceLevel VERIFIED xác nhận danh tính và phiên bản. Dẫn xuất ghi parent, parentHash và operation. Kiểm chuỗi đến nguồn gốc. Nếu brief giới hạn thao tác, khai allowed để đối chiếu phép biến đổi. |
| Thông tin quyền khi có | Giữ license, rightsEvidence, credit, scope, bundle và expires khi biết. Không tự điền quyền. License trống hoặc thiếu được ghi UNKNOWN. Không trường nào trong nhóm này là điều kiện để render và giao bản thử nội bộ. |
| Công bố riêng | Gói nội bộ có scope internal và publication NOT_ASSESSED. Không tự đưa MP4, nguồn hay dữ liệu riêng lên Git. Nếu xét phân phối gói nguồn, helper permitted kiểm scope đích, căn cứ, thời hạn, bundle và xác nhận distributionVerified riêng. Studio không có thao tác đăng công khai. |
| grounding | Một mục cho mỗi ID required, gồm id, mode, shot, asset. creative cho phần tự do. authentic cho bản gốc, supplied khi yêu cầu chính byte tệp người dùng, citation cho phát biểu dựa trên văn bản. Ba loại sau cần entity, edition, kind, sha256 đối chiếu độc lập, traits, operation và frames [đầu,cuối) thuộc shot. |
| Đối chiếu hình và chữ | box [x,y,w,h] pixel trên master. Ảnh gốc đục fit giữ tỉ lệ. Video excerpt trực tiếp giữ cùng FPS, offset tính bằng khung nguồn. Khi có chữ, khai `exclude` bằng 1–4 hình chữ nhật tuyệt đối trong box, tổng diện tích tối đa 25%. Khi đổi FPS, chỉ [Montage](Montage.md) dùng ánh xạ `nearest` có khai báo. Text caption dùng excerpt có thật trong UTF-8 và caption hiển thị qua grounding.caption. Ngoài citation phải khớp nguyên văn. Nếu gắn cue thì so cả chữ và biên. |
| Đối chiếu tiếng | mix có cue ID đúng khoảng và offset mẫu từ nguồn quy đổi mono 48 kHz. Đo tương quan từng cửa sổ 200 ms có tín hiệu. Tách nguồn gốc với stem đã xử lý. Ghi phép biến đổi cho từng bản phái sinh. |

Visual chạy preview. Director xem preview.jpg, nghe nháp, điền preview-review.json rồi approve nếu đạt. Sau render và dấu visual của job có sổ, qa-critic kiểm trong phiên sạch. Chạy qa, sao review-form.json thành observations.json. Giữ định danh và hash. Mỗi check ghi verdict PASS, FAIL hoặc BLOCKED, evidenceLevel VERIFIED, INFERRED hoặc NOT_TESTED và finding từ xem nghe. Khi có frame điền số frame tuyệt đối đã xem trong khoảng. Kiểm brief so với prompt gốc, mọi lần dùng, shot, lớp, acceptance riêng, phụ đề, bản nghe toàn bộ. So nghĩa, điều kiện, hướng, nhận dạng, biến thể và mức dễ đọc với nguồn ngoài storyboard. Chạy review để ghi quyết định kể cả khi từ chối. Với job có sổ, qa-critic dùng `reject` khi có lỗi hoặc `seal qa-critic` nếu Gate đạt. Producer mới được chạy `handoff.py deliver`. Job không có sổ dùng Gate và deliver của studio như trước. Không dùng verify thay gate. Khi thử lại, tạo thư mục riêng, không sửa gói cũ.

Máy so mọi frame trong vùng đã khai bằng sai số màu, tương quan và tỉ lệ pixel sai. Đoạn video cần khớp tốt hơn cả hai cửa sổ lệch một khung nếu có đủ mẫu. Hòa hình trong Montage dựng lại từ hai đoạn gốc theo trọng số từng khung. Nếu mốc cạnh tranh không phân biệt được, chọn đoạn có chuyển động nhận diện được. Chữ mẫu dùng font Latin mặc định Pillow. Biến đổi chưa đo được như camera chạy qua vùng, màu cách điệu, đổi tốc độ tùy ý, chữ khác font hoặc giọng bị nhạc lấn có thể bị chặn. Đây là giới hạn phép kiểm mẫu. Có thể sản xuất với engine bất kỳ khi chứng minh được cùng điều kiện. Đường này không tự hiểu nghĩa prompt, kiểm chứng giấy phép, phát hiện mọi sửa đổi nhỏ, chứng minh ai đã xem hay ngăn người kiểm soát toàn bộ tệp làm giả bằng chứng. Phải kiểm trực tiếp và chặn khi chưa xác minh nội dung hay thiếu bằng chứng QA bắt buộc. Việc chưa rõ giấy phép được ghi nhận riêng. Khi review và gate, công cụ giải mã và đo lại master, tái tạo bảng hình trong bộ nhớ và so đầy đủ số đo với báo cáo. Đổi hash không thay được bằng chứng.

## Sau bàn giao · tùy chọn

Khi cần chuẩn bị nội dung đăng, [Publish.md](Publish.md) hướng dẫn chạy `publish_pack.py` trên **một biến thể đã deliver**. Chương trình kiểm kê và chạy lại Gate hiện hành. Chọn đoạn trích để giữ toàn cảnh trên nền mờ hoặc cắt theo trọng tâm. Xuất bản dọc AAC 48 kHz, phụ đề theo mốc thoại, bản MP3 nghe trong VS Code, ảnh bìa ngang và dọc cùng `publish.md` và `publish.json` cho năm kênh. Gói nằm ở thư mục mới trong `runs/` và mang theo bản ngang đúng hash.

Nghe và xem riêng từng bản dọc, kiểm tra điểm cắt, chữ và ghi công. Phạm vi bàn giao V0.2.1 là nội bộ. Trạng thái `HOLD_BEFORE_PUBLIC_UPLOAD` yêu cầu chủ kênh xem xét trước khi đăng. Công cụ không đăng, kết nối tài khoản hay thay đổi nguồn đã duyệt.

## Hợp đồng 1 · chỉ đọc lịch sử

Bốn ví dụ UTF-8 trong [example](example/) cũng là mẫu trường bắt buộc. jobId, variantId và revision phải khớp. Đường dẫn tương đối từ thư mục biến thể. Dùng số nguyên cho frame và sample, chuỗi hữu tỉ cho thời gian, FPS và tỉ lệ. primary phủ toàn thời lượng trừ gap, tailPause khai báo. overlap cho transition. Cue chỉ giữ mốc gốc. Không tự suy diễn mặc định ngoài brief. Các bản khác phiên bản cần chuyển đổi rõ ràng trước khi đọc.

Từ root dùng Python 3.11, chạy `python -B v2/contracts.py v2/example` và `python -B v2/test_contracts.py -v`. Ví dụ âm tính tạo bằng sửa một trường trong test. Chính sách bằng chứng và quyền theo D2–D3. Không lưu thông tin đăng nhập. Kiểm môi trường lại trước khi dùng mẫu cũ.

## Cross-review tại d3ea7cf

Đã đối chiếu [review §§1–9](../TECHNICAL_REVIEW.md), [7 khảo sát](../SURVEY_CHECKLIST.md) và ffprobe 22 MP4 gồm cả bản trung gian, không tính part. studies/03/crosscheck.py -O đạt 4 master, 9 take, 6 bench và 22 cửa sổ nghỉ phim đèn lồng. R1–3 → D1–3 → T01–06,14 dùng skill và đường thay thế. R4–6 → D2,4,5 → T02,05,06,09,12,14 dùng biên tuyệt đối, nguồn và tiếng duyệt riêng. R7 → D3 → T03. R8–9 → D6–7 → T06–11. R10–12 → D8–9 → T08,11–17. Chi tiết từng AC trong tasks.md.

VERIFIED ở mẫu lịch sử gồm ảnh 01, chữ 02, mix 03, pose 04/05, lớp giấy 06, ghép 07, phim cáo và ba study. Tái dùng kỹ thuật, không nhập repo phụ thuộc runs. Không bắt PoC 24 fps, HTML, Piper hay thời lượng thành chuẩn. INFERRED về chuyển máy. NOT_TESTED cho sinh video native, 3D, âm vị và chuyển động chân thực nâng cao. Không thấy giao diện video, giọng native hoặc đồng hồ quota ở phiên này. Không kết luận về quyền ở máy khác. Không có blocker SPEC.

## Local example route

[Dawn](jobs/dawn/revisions/r1/variants/main/) minh họa bản cũ. Dùng schema 2 cho thử nghiệm mới. Từ thư mục job gọi studio.py bằng đường dẫn tuyệt đối như [AGENTS](../AGENTS.md). [Khôi phục](restore.md).

[M2 tests](M2.txt) use copies under runs/v2 and an optimized interpreter, including real FFmpeg probing, mutation during rendering and negative gates. A probe from the original Windows host and a fresh subprocess working in a different directory do not establish OS portability. The example encodes AVC. Other routes retain their own production steps and exchange the same documents. No image model was needed for the shot.

## Sound and edits

[Reef R1](jobs/reef-original/revisions/r1/variants/main/) → [R2](jobs/reef/revisions/r2/variants/main/) reuse the visual bitstream. [Injected faults and controls](M3.txt) include 25 fps signed offsets, a geometric crop test and real mux/decode controls. Mouth evidence concerns amplitude and pause frames only. VO and character use the same local voice with different speed. Follow [voice setup](../studies/01/voice/README.md) only for new takes. Use take.py on lines.json and review each recording before using score.py with v2 on PYTHONPATH. Handovers include all WAVs, so replay does not require TTS. The font is a system dependency, not redistributed. To regenerate this score from scratch use settings.json as plan.json after removing the three auto-added visual entries, with argument alternate for R2. No generation step is required to replay pinned audio.

## Multiple variants

[Hydro](jobs/hydro/revisions/r2/variants/) pairs Pillow and OpenCV rasterization. The latter is an isolated shot made by a subagent, merged by one editor. Both use the same final encoder. The pulse uses an RGBA layer over opaque RGB. See [M5](M5.json) for the cue edit, comparing unencoded RGB at the indicated frame indices. 300 ms silence inserted at sample 28,800 is a deliberate timing hold. Encoding can change unrelated pixels. [Tests](M5-gates.txt) include blocking an incomplete set. From one reviewed working directory use deliver <name> ../otherVariant for a set. Both outputs must declare the same required variants. Keep explicit revisions and an edit log with contracts.revision. This is a skill-led workflow, not an automated scheduler.

Các phim và duyệt ban đầu là bằng chứng V0.2. Xem [trạng thái kiểm chứng mới](FIX-0.2.1.md).
