# Bàn giao năm vai · V0.2.1

Dùng [Role Routing](../AGENTS.md#role-routing) cho một vai hoặc một chuỗi sản xuất. Hợp đồng nằm ở năm tệp Markdown và một sổ SHA-256 trong job. Không cần dịch vụ điều phối. Dùng Python 3.11 trở lên và [môi trường V0.2.1](README.md). Helper nạp công cụ media khi kiểm âm thanh, hình, QA hoặc giao hàng. PyYAML chỉ dùng trong test kiểm frontmatter. Để kiểm lại các thẻ và luồng bàn giao, chuẩn bị `PyYAML==6.0.3` trong môi trường test rồi chạy `python -B -m unittest discover -s v2 -p test_handoff.py -v` từ gốc repo.

## Chọn phạm vi

| Vai | Đọc | Viết và dừng ở đâu |
|---|---|---|
| [producer](agents/producer.md) | Yêu cầu, nguồn, giới hạn và ý kiến người dùng | `intake/brief.json`, `intake/capability-log.json`. Chỉ producer nhận quyết định từ người dùng và giao gói cuối. |
| [director](agents/director.md) | Brief và nguồn đã xác minh | `board/fact-sheet.md` trước kịch bản, `storyboard.md`, `lines.json` nếu có lời. Khi có mẫu, liên kết blueprint ở khu nghiên cứu. Có thể duyệt nháp theo yêu cầu producer. |
| [audio](agents/audio.md) | Lời gốc, mốc, yêu cầu âm thanh | `audio-r1/` chứa cấu hình, WAV và nguồn. Với thoại có thêm score, log thu và nghe. Phụ đề theo brief. |
| [visual](agents/visual.md) | Storyboard, dữ kiện, hình nguồn, cấu hình âm thanh và cue đã đo | `render-r1/`. Dựng preview, đợi director duyệt đúng snapshot rồi render. Giữ nguyên dữ liệu đã nhận. |
| [qa-critic](agents/qa-critic.md) | Phiên mới cho từng master. Chỉ brief, fact-sheet, master, technical, asset-manifest và nguồn liên quan | Trong bản render chỉ viết kết quả QA. Khi đạt thì đóng dấu. Nếu lỗi thì trả về một vai kèm mốc và mô tả. Không sửa sản phẩm. |

Mọi vai đọc thẻ tương ứng và từng skill trong `v2/skills/<tên>/SKILL.md` hoặc tài liệu `v2/*.md` mà thẻ yêu cầu. Trường `inputs` và `outputs` mô tả hợp đồng. `writeScope` và `forbidden` giới hạn nhiệm vụ. Cho công cụ ghi sổ, tránh sửa JSON bằng tay. Khi gọi lẻ, producer chỉ chuyển yêu cầu và thông báo kết quả. Vai được gọi hoàn thành phần của mình rồi **dừng**, kể cả khi đã có đủ nguyên liệu làm tiếp.

### Gọi bằng lời tự nhiên

- “Dùng director viết kịch bản 30 giây về một chiếc bưu thiếp bị gửi nhầm. Dừng ở storyboard và lời thoại.”
- “Dùng audio thu lời cho job tôi vừa chọn, thử hai giọng rồi giao mix và SRT.”
- “Dùng visual dựng từ storyboard và tiếng đã chốt. Gửi nháp để duyệt trước khi render.”
- “Dùng qa-critic mở phiên sạch kiểm master này. Nếu có lỗi, chỉ rõ mốc và vai phải sửa.”
- “Làm trọn một video đố vui 12 giây, có lời Việt và phụ đề rời. Duyệt độc lập rồi giao nội bộ.”

## Giao việc trong runtime

- Dùng thẻ trong repo làm chỉ dẫn. Với Antigravity có `define_subagent` và `invoke_subagent`, ánh xạ tên, mô tả và nội dung thẻ vào định nghĩa của phiên, giao đường dẫn đầu vào và thư mục làm việc. Với Codex có sub-agent, mở phiên mới không kế thừa hội thoại (`fork_turns="none"` khi có tùy chọn này). Với Claude Code, nạp thẻ trong ngữ cảnh con mới hoặc một phiên riêng. Đây là cách trao đổi qua tệp, không cần cài adapter. Không giả định IDE tự phát hiện thư mục này hay tự thực thi YAML.
- Giao đúng một vai, đường dẫn job, phạm vi ghi và mã revision. Dùng ID thật do runtime cấp cho `--session`. Các vai sản xuất có thể làm tuần tự trong cùng phiên nếu thiếu sub-agent. Dù vậy, **qa-critic luôn là phiên riêng**, không chuyển lịch sử, nhận xét, thay đổi trước đó hoặc kết quả mong đợi. Không có phiên sạch thì báo BLOCKED và giữ bản nháp.
- Helper đối chiếu ID phiên với cả lịch sử, kể cả các bản đã trả. ID và SHA-256 giúp phát hiện dùng nhầm phiên, sai file hoặc bằng chứng hết hiệu lực. Chúng không xác thực con người hay cách ly quyền ghi ở mức hệ điều hành. Cần thực sự tách ngữ cảnh và áp dụng phạm vi tệp trong runtime.

## Ví dụ chạy từ gốc repo với PowerShell

```powershell
$job = 'runs/v2/thu-co-sao'
New-Item -ItemType Directory -Path $job -ErrorAction Stop
python -B v2/handoff.py --job $job init
python -B v2/handoff.py --job $job status
```

Khởi tạo một lần. Dùng `--only director` (hoặc đúng tên vai khác) cho việc lẻ. Khi đó những đầu vào sẵn có do producer chuyển cho vai, không có dấu từ các vai chưa làm. Kiểm nguồn và yêu cầu gốc như thường. Với `--only qa-critic`, đưa thư mục render hoàn chỉnh qua `--work`. Producer phải bảo đảm độc lập vì sổ lẻ không có ID của người dựng. Job cũ không có sổ trả `UNMANAGED` khi hỏi trạng thái, giữ nguyên đường chạy studio.

- `--silent` bỏ audio. `--mix-only` dành cho âm thanh không thu lời. `--no-captions` khi không yêu cầu phụ đề. Mặc định có lời và phụ đề.
- `--reference ID` dùng tên nghiên cứu trong `runs/reference/`. Trước khi seal director phải có blueprint, hồ sơ cách ly và kết luận khả thi hợp lệ. Visual dùng cùng binding theo [Reference.md](Reference.md). Không chép mẫu vào job.
- `--max-returns 2` tính riêng cho từng vai bị trả. Chỉ khai giá trị lớn hơn khi người dùng đã chấp thuận và ghi căn cứ bằng `--authorization`. Không xoá sổ để đặt lại số lượt.

Trong mỗi phiên gán `$session` bằng mã thật của phiên hiện tại. Ví dụ dưới dùng `$env:CODEX_THREAD_ID` nếu có. Mỗi dòng seal chỉ chạy sau khi hoàn thành đầu ra tương ứng. Dừng nếu lệnh trả lỗi. Không chạy cả khối dưới một ID để giả lập năm người.

```powershell
$session = $env:CODEX_THREAD_ID
python -B v2/handoff.py --job $job verify producer
python -B v2/handoff.py --job $job seal producer --work intake --session $session
python -B v2/handoff.py --job $job verify director
python -B v2/handoff.py --job $job seal director --work board --session $session
python -B v2/handoff.py --job $job verify audio
python -B v2/handoff.py --job $job seal audio --work audio-r1 --session $session
python -B v2/handoff.py --job $job verify visual
python -B v2/handoff.py --job $job seal visual --work render-r1 --session $session
```

`--work` là đường dẫn tương đối trong job. Mặc định là thư mục gốc của job, riêng QA trọn chuỗi dùng thư mục visual đã niêm phong. Giữ brief đầu vào riêng vì studio tự ghi brief kỹ thuật. Danh sách `lines.json` gồm các cặp `id`, `text` theo thứ tự. Nếu caption khác lời đọc, director chốt `caption`. Audio thêm giọng và mốc, ghi log bằng [VieNeu](VieNeu.md) và `sound.score`. Visual chép nguyên storyboard, take, stem, SRT, mix và metadata từ cấu hình audio, bổ sung khai báo hình, nguồn và grounding trong bản `settings.json` riêng. Với phim im lặng không cần tạo WAV giả.

## Duyệt độc lập và trả bài

`verify ROLE` kiểm tất cả dấu trước vai đó và cả dấu của vai nếu đã có. Đây là quyền bắt đầu kiểm, chưa phải phê duyệt. QA không đọc `status` hay sổ để đoán lỗi. Ví dụ từ gốc repo trong phiên QA mới, đặt `$render` theo đường dẫn producer chuyển.

```powershell
$session = $env:CODEX_THREAD_ID
$env:PYTHONPATH = (Resolve-Path v2).Path
$render = Join-Path $job 'render-r1'
python -B v2/handoff.py --job $job verify qa-critic --session $session
Push-Location $render
python -B "$env:PYTHONPATH/studio.py" qa
python -B -c "import studio as s; s.guard.package(s.root,[*s.inputs(),'master.mp4','frames.jpg'],s.read('settings.json'))"
# Xem, nghe và ghi observations.json theo mẫu trống, đúng mốc và hash.
python -B "$env:PYTHONPATH/studio.py" review
Pop-Location
```

Công cụ được đọc hồ sơ kỹ thuật và nguồn để đối chiếu. Không chạy mã cảnh hay nhờ người dựng viết nhận xét. Nếu thiếu phép kiểm, báo BLOCKED. Khi `qa` thất bại kỹ thuật có `VERIFIED FAIL`, đọc lỗi, dừng phần nghệ thuật và dùng `reject`. Helper đo lại lỗi trên đúng master trước khi ghi nhận, không tạo nhận xét giả. Nếu kiểm nghệ thuật có FAIL, `review` trả mã lỗi và `approval.json` vẫn BLOCKED. Giữ nguyên kết quả ấy. Sổ ghi riêng verdict FAIL, `failedChecks`, `returnTo` và `issues`. Chọn **một** trong hai lệnh sau theo kết quả thật. Nếu có lỗi, đặt `$target` bằng vai cần sửa và `$issue` bằng lỗi quan sát được kèm mốc cụ thể.

```powershell
python -B v2/handoff.py --job $job reject --to $target --reason $issue --session $session
python -B v2/handoff.py --job $job seal qa-critic --session $session
```

Có thể lặp `--reason`. Trả director khi sai dữ kiện hoặc ý, audio khi sai tiếng, visual khi sai hình. Dấu của vai nhận và các vai sau hết hiệu lực. Dấu, tệp và lý do của bản trước vẫn được giữ để đối chiếu. Tạo thư mục revision mới rồi verify và seal lại từ đúng vai. Nếu chỉ sửa mix và timing không đổi, giữ cùng picture, kiểm hash luồng hình, ghép lại master và mời QA mới. Hết lượt thì dừng và báo producer.

## Giao gói nội bộ

Chỉ producer ban đầu thực hiện các lệnh sau khi QA đã đóng dấu PASS. Đặt lại `$session` bằng ID của phiên producer và `$job` bằng đường dẫn job.

```powershell
python -B v2/handoff.py --job $job status
python -B v2/handoff.py --job $job deliver --session $session
python -B v2/handoff.py --job $job status
```

Helper dùng lại `studio.gate`, `studio.deliver` và `studio.verify`, xác nhận hash master, lưu gói dưới `delivery/revisions/<revision>/variants/<variant>/` ngay trong job. Mỗi sổ giao một biến thể hoàn chỉnh. Hợp đồng nhiều biến thể của studio cũ vẫn giữ nguyên. Job có sổ phải giao qua helper để ràng buộc phiên, không gọi trực tiếp lệnh giao của studio. Chỉ tạo [Publish Pack](Publish.md) khi được yêu cầu, không tự đăng.

Sổ ghi từng sự kiện theo thứ tự, phiên, giờ UTC và SHA-256 từng tệp. `status` trả hash tổng của mỗi nhóm tệp và lịch sử trả bài. Nếu tệp thay đổi, dừng tại lỗi `stale`, kiểm tra nguồn và khôi phục đúng bytes đã niêm phong hoặc lập job mới theo yêu cầu thay đổi. Không ký đè. Tệp `.handoff.lock` chỉ tồn tại lúc ghi. Nếu máy dừng đột ngột, kiểm tra không có tiến trình đang ghi và đối chiếu sổ trước khi xử lý khóa.
