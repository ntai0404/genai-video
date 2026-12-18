# Chuyến cuối · diễn xuất · R5

Bản xem nội bộ 8 giây, 1632×918, 60 fps. Đối chứng là [R3 ở cùng tốc độ](../hfr/README.md). Giữ nguyên âm thanh, nhịp bảy sự kiện và hai tiêu chí nghiệm thu. R4 trong thư mục này là lượt sửa sau R3 của Chuyến cuối, tách biệt với mẫu cũ thuộc production-check.

**R5 qua kiểm tra kỹ thuật. Duyệt nghệ thuật và nghe nhìn liên tục còn BLOCKED.** Chưa phát hành. Đánh số hình từ 0.

- [x] Khóa đối chứng R3 theo SHA-256 và so trên cùng trục thời gian.
- [x] Đặt dáng toàn thân, hai điểm tựa, nhịp nước bắn, máy quay và hậu cảnh.
- [x] Bổ sung cận mắt, bàn tay giơ lên và góc mới cho hơi thở, tóc, mắt, miệng ở cuối.
- [x] Kiểm tra các hình trung gian và sửa lần lượt theo lỗi quan sát được.
- [x] Đối chiếu hai master, thời điểm hiển thị, âm thanh và lượt phát 1×.
- [x] Ghi nhận phạm vi đã kiểm và giới hạn ở mỗi lượt. Không kế thừa phê duyệt.

## Xem tại máy dựng

Từ `runs/last-train/`, mở `r5-acting/master.mp4` để xem trọn khung, `R3-R5-60.mp4` để đối chiếu ở tốc độ 1× và `qa/R3-R5.jpg` để xem bốn mốc. R3 trái và R5 phải, mỗi bên 960×540 trong bản đối chiếu. Cả hai đầu vào đều có 480 khung. Mở riêng master để kiểm độ nét.

| Mốc | Quyết định dựng và quan sát trên MP4 |
| --- | --- |
| 0–23 | Giữ khuôn mặt trong toa lúc cô cúi đầu. |
| 24–59 | Cắt vào mắt. Đồng tử đảo sang trái, trong mắt hiện phản chiếu thu nhỏ từ chính loạt người chạy. Nên xem ở kích thước thật, chi tiết nhỏ trên bản đối chiếu. |
| 60–97 | Đổi từ góc nửa thân sang toàn thân ngang ga. Thấy giày, đạp đất, nước văng và đuôi áo. Đổi lại mặt nhân vật nhỏ hơn trong cảnh này. Pha đổi chân còn nhanh, có tư thế giữ 2–3 khung. |
| 98–134 | Dùng lại nguồn giày của lần trước, chọn lại 37 hình cho hai lần hãm, rung máy theo điểm tiếp xúc. |
| 135–199 | Khi anh hít thở, vai hạ rồi nâng. Tay đi từ ngang ngực lên cạnh đầu trước cú cắt sang cô gái. Còn bước chuyển nhanh từ ngón cong sang duỗi ở 178–179. |
| 200–342 | Giữ cảnh cô gái đáp và cửa sổ trôi khỏi khung. Viền ngón cái lúc hạ tay trong cảnh từ sau lưng vẫn hơi mềm. |
| 343–381 | Rút ngắn đoạn giữ góc nghiêng để mắt khép và cằm hạ trước khi cắt. |
| 382–479 | Cắt sang góc ba phần tư. Môi khép trong nhịp thở, mắt mở khi ngẩng, tóc hất ra sau rồi hạ xuống khi nhân vật mỉm cười. Nét mặt ở góc mới mềm hơn góc nghiêng. |

## Cách làm và đối chứng lỗi

1. [Bố trí dáng](block.py) dùng lại hàm động học thuận của [R1](../guide.py) với dữ liệu CMU 127_03 đã ghim. Chiếu 12 mẫu 263 đến 329, bước 6 tại 120 Hz. GPT Image native vẽ lại theo hướng dẫn đó và mốc nhân vật, tổng cộng bảy tấm mới cho hai vòng. [Chỉ dẫn vẽ](drawing.json) do agent soạn. Dáng cuối phụ thuộc hình do model vẽ. Không suy ra bám chính xác xương từ dữ liệu hướng dẫn.
2. [Xử lý hình](inks.py) cắt bằng FFmpeg, dùng RIFE v4.6 cục bộ trong từng cú máy. So RGB của từng hình gốc sau nội suy để loại trường hợp đổi nội dung do căn nhầm khung. [Lịch hình](exposure.py) bỏ các khung lỗi giày khi hai chân giao nhau, nhòe đồng tử và đường môi bị nhân đôi. Thay đoạn đầu ngẩng mặt bằng tấm breath. Real-ESRGAN xử lý 153 + 41 + 20 ảnh kể cả phương án bị loại trong 179,59 + 47,42 + 18,31 giây trên Iris Xe. Đây là thời gian riêng khâu phục hồi. Quota AI không hiển thị, không gọi API ngoài.
3. [Dựng](cinema.py) dùng các lớp tách nền, mặt sàn, phản chiếu, hậu cảnh, nhân vật và [mưa](rain.py). Căn máy theo điểm dưới đế giày ở hai pha trụ f71–83 và f88–97. Hai tọa độ trong bản ghi là mốc thiết kế trên mặt sàn, chưa phải đo độc lập độ trượt giày thực. Nhạc có nhịp bước ở 1,18 và 1,46 giây. Gót hãm ở 1,75 và 2,03 giây.
4. Bản ghép 479 khung bị loại do hai lớp 60 Hz và MKV có độ chính xác thời gian khác nhau. Giữ ở `acting/timing-rejected.mp4`. Căn lại cả hai theo số thứ tự khung trước khi ghép, kiểm riêng độ dài từng đoạn. Nháp `r4-jump-preview/` đổi góc khi đầu còn cao. Lượt sau dùng hình nghiêng đến 401 của R3, nối trên tư thế đã cúi.
5. [R4](r4.json) kỹ thuật PASS, nghệ thuật FAIL. Vận tốc dọc hạt mưa đã theo pixel mỗi giây nhưng lại nhân tỷ lệ chiếu lần hai. Mưa thành sọc dọc. Bàn tay xòe đột ngột. R5 bỏ phép nhân lặp, kiểm biên chiều dài hạt, thêm tấm open và đặt lại thời gian ngón tay. Ở f80 trên lớp hiệu ứng riêng 816×459, chuỗi pixel dọc liên tiếp có mức xám trên 8 dài nhất giảm từ 459 xuống 12 pixel. Chỉ số dùng để tìm sọc, không đo chất lượng mưa nói chung. Giữ nguyên thư mục R4, ảnh, log và review tại máy.
6. [R5](r5.json) giải mã đầy đủ, [đối chiếu](check.py) thời gian 480 khung của mỗi tệp, nguồn, 167 khung giữ nguyên thời điểm và 39 khung đổi nhịp với R3. So độ sáng thu nhỏ chỉ để phát hiện sai thời điểm, không dùng làm điểm nghệ thuật. Hai master và bản so sánh có cùng SHA-256 của PCM giải mã, 384.000 mẫu mỗi kênh, −16,43 LUFS, −3,35 dBTP. Độ lệch đo được 0 mẫu.
7. [Phát thử](play.json) trên Chromium 145 headless, có tiếng, khung xem 1280×720. Ba lượt R5 không chụp ảnh đều không rơi khung. Lượt chụp mẫu R5 và một lượt A/B mỗi lượt rơi 1 khung. Đã xem các dải hình và nghe riêng từng MP4 chính. Thiếu đánh giá đồng thời liên tục hình và tiếng ở 1×, chưa có người duyệt độc lập. Chưa xác nhận đạt mục tiêu diễn xuất ngang studio. Không gọi deliver.

## Chạy lại tại máy

Dùng thư mục thử mới cùng cấp với `last-train`, giữ đúng các phụ thuộc và dữ liệu [R3](../hfr/README.md). Cần `r3-60/`, `art/`, `raw/`, `../production-check/anim/stride/out`, bộ RIFE, các tấm local trong `acting/`, thư mục `qa/` và công cụ phát. Không chạy đè lên bản đã kiểm. Dùng Python -B với đường dẫn tới các tệp dưới đây.

1. block.py cho hướng dẫn dáng. Đối chiếu SHA-256 tấm gốc trong bản ghi. Cần các tấm đã lưu để tái dựng, gọi lại model có thể cho ảnh khác.
2. inks.py dash glint resolve breath reach fingers greet open, tiếp theo exposure.py và inks.py finish lift hand.
3. cinema.py bg run close, sau đó rain.py, cinema.py join và take.py.
4. Theo hướng dẫn V0.2.1 từ preview tới qa, phát bằng công cụ R1 để thu log vào `play/r5-acting-play`. Sau đó compare.py, view.py, check.py. Review thủ công theo master rồi chạy check.py --review để đối chiếu quyết định chặn riêng của bản này.
5. Mã, chỉ dẫn vẽ và số đo nằm trong Git. Media, cấu hình có lời người dùng và nhật ký gốc ở máy. Phương pháp dành cho đoạn phim này, không thay đổi quy trình chung.
