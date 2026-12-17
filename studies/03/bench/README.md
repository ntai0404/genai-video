# P0 · Dựng lại bản ngang của PoC cà phê

**VERIFIED** · [input.html](input.html) là bản đóng băng của HTML do [make.py](../make.py) tạo từ [cafe.js](../cafe.js). Đo 6 lượt dựng độc lập cùng HTML. Dùng một thư mục npm mới cho cả loạt, từng lượt có thư mục xuất mới. Chạy tuần tự 1, 2, 2, 1, 1, 2 worker. [Kết quả gốc](verified.json) ghi hash, thông số, thời gian, dung lượng, đỉnh RSS từng lượt và tóm tắt từ GiveMotion đã bỏ đường dẫn cá nhân.

| Worker | Thời gian mỗi lượt (s) | Trung vị (s) | Trung vị đỉnh RSS (MiB) | Byte mỗi MP4 |
|---|---|---:|---:|---:|
| 1 | 18,668 · 16,966 · 19,192 | 18,668 | 515,5 | 1.933.544 |
| 2 | 12,413 · 13,492 · 16,166 | 13,492 | 1.086,0 | 1.933.544 |

**INFERRED** · Trên mẫu này, thêm worker rút ngắn trung vị 27,7% với đỉnh RSS trung vị gấp 2,11. Chỉ tăng worker khi có dư RAM. Ba lượt mỗi cấu hình không đủ để khẳng định tốc độ tổng quát.

**VERIFIED** · Tất cả dùng GiveMotion 0.1.9, beginframe và libx264. Cờ `--no-hardware --no-cache --workers N --json`. GM báo đúng số worker, không dùng lại frame, không cảnh báo hay lỗi trang. ffprobe thấy một track H.264 1280×720, 16 s, 24 fps, 384 frame. FFmpeg giải mã đủ video với `-xerror` và băm pixel đã giải mã. Sáu tệp trùng SHA-256 và trùng [wide.mp4](../wide.mp4). Xem trực tiếp lượt hai tại 2, 6, 11, 14 s thấy cốc nhăn mặt, muối rơi, thìa khuấy và cốc cười theo bốn tiêu đề. Xem thêm [bảng khung hình](../wide.jpg). Không có audio theo brief của bản ngang.

## Dựng lại

Từ gốc genai-video, Windows, cần Python 3.11.9, psutil 7.2.2, Node 24.3.0, npm 11.21.3, Chrome for Testing 159.0.8154.107 được GM tìm thấy, FFmpeg/ffprobe 8.0.1 và font Segoe UI. Chỉ npm dùng lockfile có hash integrity. Cần registry công khai hoặc tarball đã có trong cache. Không gọi dịch vụ AI trong vòng đo.

```powershell
python -B studies/03/bench/measure.py
# Thay <id> bằng hậu tố của thư mục in đầu lệnh
python -B studies/03/bench/verify.py runs/bench/gm-<id>
```

[measure.py](measure.py) tạo thư mục mới trong runs/bench và chạy npm ci --ignore-scripts --no-audit --no-fund --prefer-offline. Gỡ NODE_PATH và NODE_OPTIONS trong tiến trình, dùng --no-global-search-paths, kiểm tra đường dẫn package được phân giải trong thư mục vừa tạo và chạy CLI tại đó. [Lock](package-lock.json) chỉ có một package, không mượn node_modules của các clone khảo sát. [verify.py](verify.py) đối chiếu cache, worker, encoder, nguồn, lock, số byte, SHA-256 và tạo verified.json trong thư mục chạy. Nếu có wide.mp4 đi kèm, phép thử còn yêu cầu khớp byte với bản giao trên máy này. Đây là phép so khắt khe hơn điều kiện metadata V0.1.

**VERIFIED** · Thời gian tính từ khởi chạy Node đến khi quan sát tiến trình kết thúc, không cộng npm ci, doctor, check, probe, giải mã hay ghép âm. Đỉnh RSS cộng bộ nhớ resident của tiến trình và các tiến trình con, nghỉ 200 ms giữa hai lần duyệt cây. Có thể đếm trùng bộ nhớ chia sẻ, bỏ sót đỉnh và cộng độ trễ thăm dò vào thời gian. Không dùng `gm_render.seconds` thay thời gian toàn tiến trình.

**NOT_TESTED** · Đây là phép thử cài sạch phụ thuộc Node trên cùng máy. Chưa có bằng chứng từ Windows mới cài, máy khác hay cache npm trống. Dùng trình duyệt và font đã có. Không cô lập tải CPU từ công việc khác. Không đo GPU, độ trễ tạo nội dung, quota tài khoản hoặc hiệu năng video dọc có thoại.
