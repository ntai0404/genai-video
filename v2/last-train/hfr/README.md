# Chuyến cuối · R3 · 60 và 48 fps

Bản xem nội bộ ưu tiên 60 fps. Bản 48 fps để đối chiếu. R1 ở đây là bản 24 fps của [lần thử lại sau R4](../README.md). Không thay đổi bản cũ, công cụ studio hoặc tiêu chí nghiệm thu. Đánh số khung từ 0.

- [x] Khóa R1 theo SHA-256 và giữ 8 giây, 7 cảnh, nhạc và hiệu ứng.
- [x] Bổ sung hình vẽ cổ tay đi qua ngực, khuỷu đổi hướng và tóc hất trong gió.
- [x] Dựng 48 và 60 fps từ lớp nguồn. Kiểm các điểm cắt và điểm chạm.
- [x] So nhịp vung tay, khuôn mặt, ánh sáng và độ ổn định khi phát lại.
- [x] Kiểm số khung giải mã, thời điểm, âm thanh và dữ liệu nguồn trên đúng MP4.
- [x] Lưu nhận xét nghệ thuật và kiểm trạng thái bàn giao.

## Xem tại máy dựng

Từ thư mục `runs/last-train/`, mở `r3-60/master.mp4`, `r3-48/master.mp4` và `R3-24-60.mp4`. Bản A/B bên trái là `new/master.mp4` 24 fps, bên phải là R3 60 fps. Bản so sánh dùng đồng hồ 60 Hz và giữ khung R1 đến lần cập nhật tiếp theo. Cả hai bên cùng độ rộng 960 px, phát ở 1×. Dùng master riêng để soi nét.

## Phần đã vẽ và dựng lại

- R2 có bốn tấm mới do GPT Image native tạo theo [chỉ dẫn vẽ](retakes.json). Ba tấm cho khuỷu về sau, vung tay và chuyển qua eo. Một tấm cho góc nghiêng cuối. Mỗi tấm có chín ô. Giữ hình nhận diện từ phim nguyên bản. Dữ liệu chuyển động CMU của R1 chỉ còn tác dụng gián tiếp qua tấm sprint dùng làm mẫu.
- [Timing](timing.py) đặt thời gian riêng cho từng đoạn hành động. Hai nhịp hạ vai đến sau tiếng bước. Nắm tay chậm ở đỉnh, tăng tốc khi đi qua eo. [Máy quay](camera.py) bám ngang tại từng thời điểm xuất hình. [Lớp mưa](weather.py) chạy theo giây và độ sâu, hạt nước bật lên theo quỹ đạo dưới trọng lực ở 1,75 và 2,03 giây.
- [Pencils](pencils.py) dùng RIFE v4.6 trong cùng cú máy ở những đoạn phù hợp. Không nội suy từ hai phía điểm cắt hoặc giữa những cánh tay chạy. Sử dụng lại chuỗi giày đã chọn ở R1, gồm một số khung trung gian. Dựng từ các tấm cũ và mới. GPU Iris Xe xử lý 352 ảnh (kể cả phương án không dùng) bằng Real-ESRGAN trong 337,86 giây. [Ghép hình](photograph.py) trộn 72,5% nét phục hồi với 27,5% Lanczos trừ cú chạy dùng lớp riêng.
- Đã sửa cảnh báo DTS lúc dùng FFmpeg ghép hai danh sách PNG bằng cách định thời gian cho từng ảnh và đặt lại thời điểm của từng đầu vào trước khi trộn. Đồng hồ tạm 25 Hz chỉ dùng để khớp cặp PNG. Bộ 327 khung RGB trung gian có SHA-256 giống nhau trước và sau khi sửa. Hai bản dựng lại không sinh cảnh báo ở bước này. Thời gian cho lượt ghép lại cả hai bản R2 là 61,2 giây.

## Sửa cảnh vẫy tay

Lượt R2 qua kiểm tra kỹ thuật, trượt kiểm hình vì bóng kép ngón tay và cổ tay ở f314–315 tại 60 fps và f251 tại 48 fps. Giữ cả hai bản R2 trong `hfr60/` và `hfr48/`. Xem `qa/wave-r2-r3.png` tại máy, cột trái R2, cột phải R3.

- R3 có thêm một [tấm chín hình](wave-prompt.json) cho đoạn hạ tay. [wave.py](wave.py) nối loạt này vào ba hình gốc. Phục hồi thêm 45 hình gồm cả hình trung gian trong 41,49 giây. Loại hình 7 và 19 vì nhòe ngón út.
- Lượt nháp đầu nối hình 33 sang hình 17 của loạt cũ, làm cửa sổ giật sang trái và tay nhấc ngược lên. Giữ nháp ở `r3-60-first-preview/` và `r3-48-first-preview/`. Lượt cuối đi tiếp tới hình 37 trùng hình 25 của loạt cũ, kiểm SHA-256 cả trước và sau khi phục hồi nét. Tiếp từ hình 26, không giữ lặp hình chung. Mối nối đi từ f326 sang f327 ở 60 fps và f257 sang f258 ở 48 fps. Hai lượt ghép hình cuối mất tổng cộng 41,9 giây, dùng lại lớp chạy và mưa. Lịch hình sáu cảnh kia giữ nguyên như R2.
- Tổng cộng năm tấm mới dùng trong hai vòng. Thời gian nêu trên là từng công đoạn có số đo. Không cộng thành thời gian sản xuất tổng. Chi phí quota native chưa biết. Không gọi API tính phí ngoài.

## Đối chiếu bản đã giải mã

| Bản | Khung trong 8 giây | Hình chạy khác nhau / số khung chạy | Bước lớn nhất của nắm tay khi lên và xuống | Số khung rơi trong 3 lượt không chụp |
| --- | ---: | ---: | --- | --- |
| R1 24 fps | 192 | 9 / 15 | 173,6 và 168,8 px | Chưa đo lại |
| R2 48 fps | 384 | 19 / 30 | 49,8 và 50,6 px | 0, 5, 0 |
| R2 60 fps | 480 | 21 / 38 | 49,8 và 50,2 px | 1, 0, 1 |
| R3 48 fps | 384 | 19 / 30 | 49,8 và 50,6 px | 0, 0, 0 |
| R3 60 fps | 480 | 21 / 38 | 49,8 và 50,2 px | 2, 0, 0 |

[Đo cổ tay](wrist.py) lấy tâm vùng màu da gần vị trí nắm tay đã đánh dấu trên tranh 544×306 trong đoạn vung tay phía gần máy. Khoảng cách giữa hai mẫu liên tiếp thay đổi theo nhịp lấy mẫu. Chỉ dùng để tìm bước nhảy cục bộ, không bao gồm máy quay, không đo vận tốc hay chấm giải phẫu. Số hình chạy đếm theo mã tấm và ô khác nhau. Một hình có thể được giữ nhiều khung trong khi nền và mưa vẫn chạy.

- **Hình.** Ở 1,0–1,63 giây, nhìn thấy khuỷu tay đi ra sau, tay ngang eo, rồi nắm tay đi qua ngực. Góc đầu còn khá cố định, vạt áo đổi đường viền. Cảnh giày vẫn có pha giữ hình. Cảnh tàu đi giảm bóng kép lớn ở ngón út và cổ tay, còn nhòe cục bộ ở viền sáng ngón cái khi soi gần. Lúc ngẩng mặt, thấy tóc sau gáy hất lên và khóe miệng nâng nhẹ. Tóc còn bám khá sát thời điểm đầu đổi hướng. Chưa kết luận cải thiện đồng đều về nét vẽ hoặc sức nặng chuyển động trên cả phim.
- **Kỹ thuật PASS.** H.264 1632×918, đúng mọi timestamp, không có khung đen theo kiểm tra của studio. Âm thanh giải mã trùng SHA-256 với R1, stereo 48 kHz, 384.000 mẫu mỗi kênh, lệch 0 mẫu, −16,43 LUFS và −3,35 dBTP. Đã nghe cả tám giây riêng từng master, nghe tiếng mưa, nhạc, bước và tiếng tàu. Không thoại.
- **Phát 1×.** Chromium headless 145, khung xem 1280×720, có giải mã âm thanh, không mute. Số lần rơi khung trong bảng lấy từ bộ đếm trình phát cho từng lượt. Lượt có chụp ảnh R3 rơi 1 khung ở 60 fps và 0 ở 48 fps. Kết quả chỉ áp dụng cho các lượt chạy này. Chọn 60 fps để xem thêm hai tư thế trong cảnh chạy. Giữ 48 fps để đối chiếu trên máy này.
- **Duyệt nghệ thuật R3 BLOCKED.** Đã soi dải hình từ master, ảnh chụp khi phát và nghe PCM riêng. Chưa quan sát nghe và nhìn đồng thời liên tục 1×, chưa có duyệt độc lập. Hai điều kiện `production-acting` và `continuous-av-1x` còn BLOCKED. Studio từ chối cả hai bản khi kiểm tra gate, đúng với `approval.json` còn BLOCKED. Không đóng gói, không phát hành và không xác nhận chất lượng ngang studio.

## Dấu vết

- Kết quả [R3](r3-checked.json), [phát lại R3](r3-playback.json), đối chứng [R2](hfr-checked.json) và [phát lại R2](hfr-playback.json). Tệp chứa hash, số đo và trạng thái. Bản gốc, tranh, âm thanh, phản hồi, bảng hình, nhật ký và video chỉ ở máy dựng trong `runs/last-train/`. Dùng `qa/`, `play/`, các thư mục theo bản và tốc độ để đối chiếu. Ảnh phát lại chỉ là mẫu.
- [Kiểm chứng](verify_hfr.py) chạy tại `runs/last-train/` với `python -B ../../v2/last-train/hfr/verify_hfr.py --r3 --post-review`. Bỏ `--r3` cho R2. Lệnh đo lại và ghi số liệu tại `qa/`. Tuỳ chọn `--post-review` kiểm trạng thái bị chặn của đúng ca này.
- Dựng lại cần bản sao riêng dữ liệu [R1](../README.md), các tấm local `art/{drive,pass,swing,lift2,bridge}.png`, RIFE, Real-ESRGAN, Vulkan, FFmpeg, Arial và các thư viện Python của R1. Tạo mới thư mục `hfr/` và giữ nguyên `new/`. Chạy pencils, weather, photograph, stage_hfr với 60 và 48 cho R2. R3 dùng lại lớp chạy, mưa và bảng hình R2, thêm wave, photograph với đối số 3, stage_hfr với `--r3 60 48`. Duyệt nháp từng bản rồi render, qa, phát và đo bằng trình phát của ca R1, pair, playback, kiểm hình tiếng và review theo quy trình dự án. Dùng `--r3` cho pair và playback của R3. Cần xác minh lại từng master mới. Không tái sử dụng phê duyệt.
- Mã riêng cho phim này. Không thay đổi quy trình sản xuất chung. Git không có đủ tài sản để dựng lại chính xác từ một bản clone trống.
