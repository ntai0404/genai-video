# genai-video V0.1

Một coding agent đọc prompt, viết nội dung và chuyển động, xem ảnh rồi sửa từng cảnh. CLI local tạo các tệp, chạy GiveMotion 0.1.9, kiểm soát lượt sửa và đo video bằng ffprobe. Kết quả là MP4 H.264 không âm thanh, 1920×1080, 30 fps, dài 15–30 giây.

## Chạy từ prompt

Mở project trong coding agent có khả năng xem ảnh và yêu cầu tạo video, ví dụ “Tạo video 18 giây giải thích ba giai đoạn nhật thực toàn phần bằng tiếng Việt.” Agent thực hiện [quy trình trong AGENTS.md](AGENTS.md). Lệnh `start` chỉ ghi nhận prompt. Không có model tự chạy trong terminal. Để tích hợp vào agent có sẵn, truyền hai hàm `draft` và `inspect` theo interface `Author` rồi gọi `new PipelineController(agent).execute(prompt, outputDir)`.

## Thiết lập local

Cần Node.js 20+, FFmpeg, ffprobe và Chrome được GiveMotion nhận diện. Chạy tại thư mục có package.json.

~~~powershell
npm.cmd ci
npm.cmd run build
npx.cmd givemotion doctor
ffprobe -version
~~~

## Tái hiện ví dụ nhật thực

Ví dụ có sẵn phần sáng tác trong [examples/eclipse.mjs](examples/eclipse.mjs). Với prompt khác, agent soạn nội dung mới. Mỗi lần chạy dùng thư mục job mới để bảo toàn các lần trước.

~~~powershell
$job = 'runs/demo-' + [guid]::NewGuid().ToString('N')
node dist/src/cli.js start $job 'Tạo video 18 giây giải thích ba giai đoạn nhật thực toàn phần bằng tiếng Việt.'
node examples/eclipse.mjs "$job/draft.json"
node dist/src/cli.js preview $job
~~~

Xem `sheet`, các PNG theo thời gian và `check.json` trong thư mục `dir` vừa trả về. Agent ghi đánh giá thực vào `$job/evidence.json` theo [kiểu Review](src/review-qa.ts). Dùng `revision` và mốc thời gian từ `frameTimes` của lần chạy này. Mỗi cảnh cần ít nhất một nhận xét có căn cứ. Dừng nếu không thể xem ảnh.

~~~powershell
node dist/src/cli.js review $job "$job/evidence.json"
if ($LASTEXITCODE -eq 0) { node dist/src/cli.js render $job }
~~~

Exit 2 yêu cầu sửa. Xem `state.json`, cập nhật bản nháp và chạy `node dist/src/cli.js edit $job 'Mô tả thay đổi'`. Nếu chỉ thiếu mẫu thời gian, giữ nguyên bản nháp để CLI tự lấy thêm ảnh. Sau đó xem ảnh mới và đánh giá lại. Exit 1 báo lỗi hoặc hết ngân sách. Không tự chạy lại Render.

Thư mục `revision-*` lưu script, storyboard, HTML, kết quả Check, Snapshot và Review. Khi thành công, CLI trả đường dẫn đến `output.mp4` và ghi `verify.json` cùng thư mục. Chỉ giao file khi trạng thái job là `done`. Giữ nguyên vị trí thư mục job trong lúc chạy vì state dùng đường dẫn tuyệt đối. Các tệp trong `runs/` là dữ liệu local và được bỏ qua trong Git.

## Kiểm thử

- `npm.cmd test` build TypeScript và chạy kiểm thử Node, gồm 20 thuộc tính với fast-check. Các tình huống điều phối dùng tiến trình giả lập, gồm cả lỗi và trường hợp thay đổi bằng chứng sau duyệt.
- `npm.cmd run test:render` cần `poc/gm/index.html` và môi trường render thật. Test sao chép composition vào hai thư mục mới, chạy Check và Snapshot, render hai lần rồi so duration, resolution và fps. Không sửa PoC gốc.
- [Danh sách công việc](.kiro/specs/genai-video/tasks.md) liên kết từng đầu việc với yêu cầu.
