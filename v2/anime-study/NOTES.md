# Hồi âm · Nhật ký dựng và kiểm tra

Thử nghiệm riêng dưới v2/anime-study. Hai phim chỉ là vật liệu đánh giá. Không đăng ký job phát hành, không ghi đè lịch sử frontier hay sửa studio. Mốc thời gian theo giờ Việt Nam ngày 18/12/2026. Bắt đầu tìm nguồn khoảng 17:36. Chốt [kế hoạch](PLAN.md) và phiếu A, B ở 2515788 trước lần sinh đầu. Công cụ sinh dùng hạn mức sẵn có. Phiên không hiển thị số token, tín dụng ảnh, điện năng, VRAM đỉnh hoặc chi phí quy đổi. Không gọi dịch vụ AI trả phí ngoài.

## Từ hình gốc đến bản A

- 17:40:03–17:41:01. Tạo cận mặt trên một bảng diễn. Giữ máy, trang phục, điểm sáng cửa và trâm. Thay đổi trạng thái mí, hướng đồng tử, cằm rồi mới đến miệng. Dùng kết quả này làm mẫu gốc. Tất cả hướng dẫn và thời điểm từng lần nằm trong [prompts.json](prompts.json).
- 17:41:20–17:42:46. Dùng mẫu mặt cho góc rộng hơn của cú xoay. Sau góc nghiêng là gáy, vai xoay và tóc văng ngược. Không dùng tranh phim chuẩn làm đầu vào.
- 17:43:01–17:43:49. Dựng cận máy điện báo theo ánh sáng phòng. 17:43:20–17:45:01. Dựng biển đồng thời, lấy bảng xoay làm tham chiếu màu. Tỉ lệ từng ô quá rộng. 17:45:13–17:46:21. Sửa bằng native từ chính bảng biển để tránh xén cánh và bờ. Giữ sea.png làm đối chứng, chọn sea2.png.
- [cells.ps1](cells.ps1) dùng FFmpeg đọc ô hình và cắt mép theo tọa độ đo trên đúng bốn bảng. Mỗi hình làm việc 480×270. Từng ô gốc chỉ rộng khoảng 480–557 pixel. Phóng khi xuất không khôi phục được nét mảnh. [cut-A.ps1](cut-A.ps1) ghi thời gian giữ từng tư thế vào danh sách dựng. Giữ lâu lúc chờ và khi nụ cười đã thành hình, rút lại lúc ngoảnh. Không viết chương trình vẽ nhân vật.
- Nháp đầu bị lỗi timestamp ở demuxer concat, video chỉ còn 0,125 giây trong khi tiếng dài 6 giây. Đã ghi thời lượng từng lần phơi hình, kiểm lại nháp, nghe tiếng và xuất lại. Bản lỗi không dùng để đánh giá. [mux.ps1](mux.ps1) dùng chung cả hai phim. Bản A xong 17:47:13, khoảng 7 phút 10 giây từ khi bắt đầu sinh hình, gồm chờ sinh, dựng và sửa nháp. FFmpeg báo 6,685 giây và 307.792 KiB bộ nhớ đỉnh cho lần xuất chính.

## Từ A đến B

- 17:47:38 bắt đầu thử nội suy cặp tư thế. Dùng [bản Windows 20221029](https://github.com/nihui/rife-ncnn-vulkan/releases/tag/20221029) chạy cục bộ trên Intel Iris Xe. Đã thử rife-anime trên một phần cảnh cá, hai dáng cánh vẫn chồng nhau. Chọn rife-v4.6. [rife.ps1](rife.ps1) chạy từng shot riêng trong 13,69 giây cho lượt chính. Kiểm trùng pixel giữa mọi tư thế nguồn và vị trí tương ứng trong chuỗi RIFE. Không để nội suy vượt cú cắt.
- Soi mốc ngón tay, mí mắt, góc hàm, lọn tóc và cánh. Ảnh trung gian giữa tư thế biển 8 và 9 bị lẫn với mây, nhất là flow-sea2/031.png. 17:49:07–17:49:59 dùng hai tư thế đã chọn làm đầu vào để sinh riêng dáng dang ngang. Thay phần hỏng bằng bridge.png tại 5,250–5,333 giây. Hình này giữ trăng và chân trời gần đúng nhưng thay đổi nét sóng và điểm sáng. Không thể quy toàn bộ khác biệt giữa A và B cho RIFE.
- [cut-B.ps1](cut-B.ps1) là danh sách chọn tay sau khi xem. 79 vị trí lấy từ kết quả nội suy, phần còn lại là hình gốc, tư thế bổ sung và thời gian giữ. B xong 17:50:30, tốn thêm khoảng 2 phút 52 giây từ phép thử nội suy đầu, gồm cả xem và sửa, sau khi đã có toàn bộ tài sản chung. Xuất chính 7,425 giây, 306.704 KiB bộ nhớ đỉnh. Tổng từ lần sinh đầu đến khi có cả hai bản khoảng 10 phút 27 giây, chưa tính nghiên cứu và nghiệm thu. Sáu lượt sinh hoặc sửa mất khoảng 6 phút 53 giây cộng dồn, có lượt chồng thời gian. Đây là một lần chạy.
- Một agent âm thanh làm [nhạc và hiệu ứng](score/README.md) song song. Năm lần phối, bản chốt hạ tiếng vải gắt ở 3,2–3,9 giây. Giai điệu piano đáp tiếng điện báo. Nền mưa lùi, nhạc mở ở cú cắt ra biển. Toàn bộ âm được tổng hợp tại máy từ đầu. Không thoại, không dùng nhạc gốc của phim tham chiếu.

## Kiểm đúng vật liệu

[Nhật ký](evidence.json) chứa định danh nguồn, định danh hai đầu ra, lần phát của hai bên, thông số kỹ thuật và so âm. Giải mã cả hai MP4 bằng FFmpeg với -xerror. Mỗi MP4 dài 6 giây, H.264 1280×720 24 hình/giây và AAC stereo 48 kHz. Cùng SHA-256 của luồng AAC. So tương quan sau khi hạ cả mix lẫn MP4 về mono 48 kHz ở bảy cửa sổ 200 ms, độ lệch đỉnh 0 mẫu. Điều này kiểm việc đặt tiếng lên phim, không xác nhận ý đồ nghệ thuật.

Đã phát cả ba tệp đến hết ở 1× trên Chromium, bật luồng tiếng. Xem chuỗi ảnh ghi từ video đang phát, nghe trọn âm giải mã của từng MP4 ở tốc độ gốc qua đường nghe mono rồi soi thêm đúng khung ở các mốc nghi ngờ. Phiên này không có đầu vào video liên tục kèm tiếng cho người đánh giá AI. Phép đánh giá cảm giác xem nghe đồng thời liên tục còn BLOCKED, chưa có khán giả người thật. Không dùng lượt phát, số hình hoặc kết quả kỹ thuật để điền PASS nghệ thuật.

## Mở lại tại máy

Trong runs/anime-study, mở watch.html để xem liên tiếp bản chuẩn và hai bài thử. Các tệp *-play/log.json lưu mốc phát. Phim chuẩn và hình trích từ phim chuẩn chỉ dùng tại máy. Gói Hoi-am-internal.zip lưu phim thử, tệp nguồn tự tạo và bằng chứng, không kèm phim chuẩn, phần mềm hay trọng số. Kho Git chỉ giữ hồ sơ, lệnh dựng và nguồn âm thanh. Không thể dựng lại chính xác từ prompt nếu thiếu PNG của lần sinh này.

Để tái dựng, giải nén gói vào thư mục trống, đặt bản RIFE đã nêu tại runs/anime-study/tools/rife-ncnn-vulkan-20221029-windows. Từ runs/anime-study trong bản giải nén dùng PowerShell chạy tuần tự lệnh dưới đây với FFmpeg và FFprobe trên PATH. Kiểm mã thoát từng lệnh. Mỗi lệnh dành riêng cho phim này, không thêm điểm vào cho sản phẩm.

```powershell
$n = '../../v2/anime-study'
& "$n/cells.ps1"
& "$n/cut-A.ps1"
& "$n/mux.ps1" A
& "$n/rife.ps1"
& "$n/cut-B.ps1"
& "$n/mux.ps1" B
```

Lệnh xuất ghi đè phim cùng tên trong bản giải nén. Đối chiếu lại nếu đổi phiên bản công cụ, phần cứng hoặc kết quả sinh.
