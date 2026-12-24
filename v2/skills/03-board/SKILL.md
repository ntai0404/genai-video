---
name: board
description: Duyệt nhịp
---
# Duyệt nhịp · V0.2.1

## Khi bình một tác phẩm có thật

1. **Story-First.** Trước khi viết kịch bản, lập hoặc kiểm lại [`fact-sheet.md` theo hướng dẫn](../reference-study/SKILL.md) ngay trong job, kể cả khi không có mẫu phong cách. Xem cảnh trước và sau. Chốt diễn biến, động cơ, góc nhìn và nghịch lý có thật. Thiếu bằng chứng bắt buộc thì BLOCKED. Bác mọi câu đùa cần bóp méo tình tiết, gán lời hoặc chế thêm quy tắc. Nếu bỏ thủ pháp của mẫu mà không còn chuyện để bình, chọn lại tình huống.
2. **Văn nói.** Viết như đang kể cho một người cụ thể. Đọc thành tiếng. Cho một câu dẫn đủ dài để tạo đà rồi đáp cực ngắn, hoặc ngừng hẳn để hình phản bác. Dùng khẩu ngữ và ví von hợp cảnh, phân biệt lời người kể với trích dẫn. Bỏ chuỗi câu đều 6–8 tiếng liệt kê diễn biến, tiếng đệm vô cớ và lời giải thích sau khi người xem đã hiểu. Nếu câu có thể dán sang bất cứ phim nào, viết lại.
3. **Kiểm từng câu.** Trong storyboard ghi ID lời, mã dữ kiện, khoảng hình đích, shot và mốc nguồn, từ cần nhấn, chi tiết người xem thấy ngay khi nghe từ đó, mối quan hệ giữa hai lớp, khoảng đọng. Có thể nói ngược điều mắt thấy khi bản thân cảnh giải thích được sự mỉa mai. Không dùng một cảnh bất kỳ cùng nhân vật để minh họa. Chỉ khoanh, phóng hoặc đặt chữ khi xác định được chi tiết cần chỉ và lý do người xem dễ bỏ lỡ.
4. **Chọn diễn xuất bằng tai.** Với review hài, thử các giọng trên cùng câu khó trong ngữ cảnh. Thu ít nhất ba take cho mỗi câu chốt quan trọng, thay ngắt hơi hoặc trọng âm. Nghe cả câu dẫn và cú đáp, ghi lựa chọn và lý do loại theo mã take. Bỏ bản đọc đều, hụt chữ, rè, nhấn nhầm dù ASR đúng. Chỉnh nhịp bằng câu chữ, cách đọc và điểm cắt. Thử có và không có hiệu ứng, bỏ tiếng cười làm hộ khán giả. Để ít nhất 0,9 giây sau khi cú đùa đã hiểu được, tính từ điểm muộn hơn giữa hình và lời.
5. **Duyệt ở 1×.** Xem bản nháp có tiếng, xem tắt lời rồi nghe riêng phần kể. Rà lại lần cuối trên master. Có thể chỉ đúng chi tiết gây cười và động cơ nhân vật từ cảnh đã trích hay không? Nhịp nói có phục vụ cách nhìn riêng của người kể không? Ghi phát hiện cụ thể vào phiếu duyệt. Nếu gượng, sai ý hoặc lạc cảnh, đánh FAIL và quay lại sửa. Gate kỹ thuật và số đo chỉ xác nhận phần được đo. Không coi tự duyệt là người dùng đã chấp nhận.

## Duyệt chung

- Đầu vào — brief, take nháp nếu có.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Ánh xạ ý sang ID shot, góc, hướng, hành động, continuity và cue. Xem nháp, nghe thử nếu có tiếng và ghi mốc cùng người duyệt.
- Đầu ra — storyboard.md và preview.
- Kiểm — Đối chiếu từng ý với hình và tiếng.
- Dừng khi chưa duyệt.
- Thay thế — bảng phân cảnh tĩnh kèm tiếng nháp nếu cần.
- Đặt shotAssets theo s1, s2… và cue cho từng lần dùng. Chốt vùng, hướng, đoạn nguồn, ID và điều kiện nghĩa của lời/chữ. So animatic với bản chuẩn ngoài storyboard. Ghi quyết định và mốc xem nghe trong preview-review.json, gọi approve không kèm câu nhận xét. FAIL hay BLOCKED thì dừng.
- Một shot có thể đủ. Chọn nháp phù hợp, chỉ nghe khi có tiếng. Nêu đoạn giữ nguyên có chủ đích theo frame. Duyệt trước thao tác, diễn xuất hoặc chuyển động khó nhất khi có.
- Khi có [nghiên cứu mẫu](../reference-study/SKILL.md), kiểm `reference.py verify`. Đọc `macroEssence`, `requiredAssets`, `feasibilityVerdict` trước `principles` và `phases`. Dừng nếu BLOCKED, thiếu quét toàn cảnh bắt buộc hoặc thiếu cảnh gốc đã duyệt. Báo phần thiếu, không ghép cảnh thay thế. Ánh xạ từng trích dẫn thật vào EDL, shot, nguồn và vùng kiểm trên master. Phân biệt lớp bình luận sáng tạo với bằng chứng hình ảnh. Viết storyboard riêng theo brief, căn thời lượng theo lời đã thu, độ đọc và khoảng đọng. Không co giãn đồng loạt theo bảng frame gốc. Với tư liệu, dùng `montage.bind` để tạo khai báo nguồn trước khi [gắn danh sách cách ly](../../Reference.md#bind) bằng `reference.bind`, rồi chạy `sound.score` và preview. Giữ trường `reference` qua các bản sửa và không nhập tệp nghiên cứu vào job.
