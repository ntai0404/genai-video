# genai-video · Product Capability Map V0.2.1

**Người dùng mô tả điều người xem cần hiểu, làm được hoặc cảm nhận. Agent dùng workspace để lập kịch bản, tìm hoặc tạo tư liệu, dựng video, kiểm tra và bàn giao bản nội bộ có thể sửa tiếp.**

Phù hợp nhất với nội dung ngắn có mục tiêu rõ. Ví dụ, một cửa hàng muốn người mua nhận ra mẫu tai nghe và đọc được hai lợi ích khi màn hình tắt tiếng. Agent cần tìm đúng ảnh, xác minh tính năng, bố trí chữ và kiểm tra MP4. Với truyện kể cho trẻ nhỏ, tiêu chí lại là lời kể dễ nghe và hình giúp theo dõi câu chuyện.

[Hướng dẫn sử dụng](README.md) · [Luồng sản xuất](AGENTS.md) · [Bằng chứng vận hành](v2/PRODUCTION-CHECK.md) · [Số đo kiểm thử](v2/fresh-agent-20261219.json)

## Nên giao việc gì?

**Đã dùng được** nghĩa là có đầu ra và kiểm chứng trong phạm vi nêu ở từng dòng. **Một phần** nghĩa là một số phần của yêu cầu đã đạt. **Thử nghiệm** có mẫu hoặc số đo nhưng chưa đủ căn cứ cam kết chất lượng. **Chưa hỗ trợ** là chưa có cách hoàn thành được nghiệm thu trong workspace này.

| Người dùng cần | Đầu vào minh họa | Đầu ra và giới hạn | Trạng thái và căn cứ |
| --- | --- | --- | --- |
| Hướng dẫn thao tác | Ứng dụng, thao tác và kết quả mong đợi | Clip cho thấy trạng thái trước và sau, phím cần bấm, kết quả có thể làm theo. Cần truy cập được giao diện thật. | Đã dùng được · [Space trong Chromium](v2/PRODUCTION-CHECK.md) và [tìm từ trong Chrome](#ba-phiên-agent-độc-lập) |
| Giải thích kiến thức | Một hiện tượng và nhóm khán giả | Kịch bản và chuyển động minh họa từng ý. Ví dụ nhật thực dùng đường V0.1 im lặng. | Đã dùng được · [Nhật thực](artifacts/v0.1/runs/final/revision-tjswlx/output.mp4), [Thủy điện](v2/jobs/hydro/revisions/r2/variants/) |
| Kể chuyện bằng tranh và lời Việt | Nhân vật, tình huống, người nghe và giọng mong muốn | Hình minh họa theo diễn biến, lời kể, có thể kèm phụ đề. Âm sắc tổng hợp còn nghe thấy. | Đã dùng được · [Đèn nhà bà](v2/PRODUCTION-CHECK.md), [chiếc ô vàng](#ba-phiên-agent-độc-lập) |
| Chữ động, meme và nội dung dọc | Tình huống, thông điệp, kích thước đích | Clip dọc kết hợp chữ, nhịp và tiếng báo. Cần kiểm vùng giao diện che chữ ở từng kênh. | Đã dùng được · [Gửi tệp 99%](v2/PRODUCTION-CHECK.md) |
| Giới thiệu một sản phẩm thật | Tên, phiên bản, ảnh hoặc nguồn cần giữ, điểm nổi bật | Video giữ đúng sản phẩm và đặc điểm có nguồn. Chất lượng quảng cáo cao cấp và hiệu quả bán hàng chưa được đo. | Đã dùng được cho giới thiệu · [Pico 2](v2/PRODUCTION-CHECK.md), [tai nghe Sony](#ba-phiên-agent-độc-lập) |
| Phân tích đối tượng thật | Đối tượng, dữ kiện cần giải thích, tài liệu tham khảo | Ảnh và chữ đối chiếu với nguồn, có thể thêm phân tích, lời dẫn và phụ đề. | Đã dùng được với vùng và thời điểm xác định · [Evil★Twin](v2/FIX-0.2.1.md) |
| Dựng phim từ cảnh quay thật | Tư liệu phù hợp và cảm xúc mong muốn | Cắt các đoạn đã có, chọn nhịp, phối nhạc và không khí. | Đã dùng được · [Dải sáng](v2/PRODUCTION-CHECK.md) |
| Nội dung lấy âm thanh làm trọng tâm | Bản thu và đoạn muốn sử dụng | Clip sóng biển với đồ họa theo hai kênh, giữ đúng âm thanh từ bản thu. | Đã dùng được · [Sóng vỗ](v2/PRODUCTION-CHECK.md) |
| Phim hoạt hình 2D | Kịch bản, nhân vật và bối cảnh | Có phim ngắn nguyên bản, độ mượt và diễn xuất chưa ổn định. | Một phần · [Nhờ gió về trời](integrated/lantern/README.md) là thử nghiệm độc lập |
| Diễn xuất anime, khớp khẩu hình chi tiết, hoạt hình 3D | Cảnh có hành động hoặc lời thoại khó | Đã thử các đoạn riêng lẻ. Hồi âm trượt chuẩn chuyển động. Chuyến cuối R5 còn chờ duyệt nghệ thuật. | Thử nghiệm · [Hồi âm](v2/anime-study/README.md), [R5](v2/last-train/acting/README.md), [các phép thử riêng](v2/frontier/README.md) |
| Tự sinh cảnh phim người thật theo yêu cầu, tự xuất bản đa nền tảng | Kịch bản bất kỳ hoặc lịch đăng | Chưa có kết quả tổng quát được nghiệm thu cho sinh video trực tiếp hay quy trình đăng tự động. | Chưa hỗ trợ · [Giới hạn](README.md#giới-hạn-vận-hành), [bàn giao](v2/skills/08-deliver/SKILL.md) |

## Người dùng có thể yêu cầu gì trong quá trình làm?

| Việc | Ví dụ đầu vào → kết quả | Phạm vi |
| --- | --- | --- |
| Phát triển ý tưởng | Mục tiêu và khán giả → nội dung, phân cảnh, thời gian từng ý | [Agent soạn và lựa chọn](v2/README.md#method). Cần môi trường cho phép xem, nghe và dùng công cụ liên quan. |
| Tìm và giữ đúng tư liệu | Tên sản phẩm, URL hoặc tệp → nguồn đã chọn, phiên bản, trích dẫn, quyền nếu có | [Tìm kiếm phụ thuộc agent](v2/skills/01-discover/SKILL.md). [Công cụ](v2/grounding.py) tải và so với nguồn đã chọn. Thiếu bản gốc bắt buộc thì dừng phần phụ thuộc. |
| Phối hợp tư liệu với phần sáng tạo | Ảnh gốc và lời giới thiệu → bố cục, chữ, nền mới | [Khai báo từng lần dùng](v2/README.md#sources). Đối chiếu được vùng và thời điểm đã khai. Kiểm nghĩa, điều kiện của thông số và tính thuyết phục vẫn cần người duyệt hoặc agent. |
| Dựng hình và thay đổi định dạng | Hình, nội dung hoặc video dựng sẵn → MP4 ngang, dọc hoặc nhiều phiên bản | [Chọn cách dựng](v2/README.md#method). Đường local cần kích thước chẵn, H.264, FPS cố định. Có thể phải bố trí lại chữ và cảnh cho từng tỷ lệ. |
| Thêm hoặc bỏ tiếng và chữ | Lời, bản thu, nhạc, hiệu ứng → bản phối, SRT rời hoặc chữ gắn vào hình | [Âm thanh](v2/skills/05-audio/SKILL.md) và [kiểm bản phối](v2/sound.py). AAC 48 kHz mono hoặc stereo. Lời Việt dùng được, diễn xuất hội thoại nhiều vai còn hạn chế. |
| Sửa theo góp ý | Đổi một câu, cảnh hoặc nhạc → revision mới, giữ bản trước | [Reef](v2/README.md#sound-and-edits) giữ nguyên hình khi đổi tiếng. [Hydro](v2/M5.json) sửa thời điểm và phụ đề liên quan. Khả năng sửa riêng phụ thuộc nguồn và lớp đã giữ. |
| Kiểm tra và tiếp quản | Master và yêu cầu → số đo, nhận xét, trạng thái, gói có nguồn và hướng dẫn phục hồi | [QA](v2/skills/07-qa/SKILL.md) và [bàn giao](v2/skills/08-deliver/SKILL.md). Gói nội bộ không cấp phép phân phối. Tái tạo giống hệt cần đúng tài nguyên đã lưu. |

## Cách đọc kết quả

- Agent chọn phương pháp, sáng tác và kiểm nội dung. [Studio](v2/studio.py) nhận dữ liệu đã soạn. Chưa có thao tác một bước tự sản xuất phim từ văn bản.
- [Kiểm kê](v2/studio.py) xác nhận bộ tệp. Cổng nghiệm thu đo lại master và kiểm bằng chứng và phê duyệt của đúng bản dựng. Ví dụ Evil★Twin R1 thiếu phân loại nguồn. Với R2, 8 lần đối chiếu ảnh và chữ đạt nhưng thay đổi công cụ đòi duyệt lại trước khi giao mới. Gói lịch sử không tự mang theo phê duyệt hiện tại.
- Đối chiếu chữ mẫu, ảnh, đoạn video và tiếng có giới hạn về phông, tỷ lệ, đổi tốc độ, lớp phủ và mức trộn. Nguồn chính xác vẫn có thể bị diễn giải sai. Khung hình thay đổi vẫn có thể che việc chủ thể đứng yên.
- Với hướng dẫn, ưu tiên thao tác có thể làm theo. Với truyện, ưu tiên cảm xúc, lời kể và nhận diện. Với sản phẩm, ưu tiên phiên bản và dữ kiện. Chỉ dùng diễn xuất, điều khiển khớp, nội suy hoặc khớp miệng khi cần cho brief. Ba lần thử chưa đo năng suất hàng loạt, phim dài hay hiệu quả thương mại.

## Ba phiên agent độc lập

**19/12/2026 · CLOSED · 3/3 PASS trong phạm vi kiểm thử.** Ba phiên mới chỉ nhận đường dẫn workspace và một yêu cầu tự nhiên mỗi phiên. Cả ba chọn cách làm phù hợp mà không cần hướng dẫn bổ sung. Không thấy việc bắt buộc dùng công đoạn đặc thù anime. Cả ba chọn cùng công cụ dựng cảnh nhưng khác nguồn đầu vào, cách kể và tiêu chí kiểm.

| Bài mới | Kết quả | Tổng thời gian gần đúng | Riêng render | Công sức và khả năng tái sử dụng |
| --- | --- | ---: | ---: | --- |
| Tìm từ trong Chrome, 10 giây | Một cảnh, ba bước. Gõ “hoa”, nhấn Enter chuyển từ 1/2 sang 2/2. Khớp 250 khung vùng quay. | 14 phút 40 giây | 12,94 giây | Bố cục đơn giản, quay khó do cửa sổ mất tiêu điểm và khung quay bị cắt. Dùng lại dải hướng dẫn, cần ghi lại thao tác mới. |
| Ô vàng tìm lại chủ, 15 giây | Bốn cảnh, năm câu kể. Đôi ủng đỏ giúp nhận ra bé Na. Giọng rõ, hơi đều. | 10 phút 43 giây | 88,59 giây | Ba lượt thu giọng. Dùng lại cách canh nhịp. Phần vẽ và hành động phụ thuộc câu chuyện. |
| Sony WH-1000XM5 đen, 12 giây | Ba cảnh không tiếng, hai góc chụp thật. Thể hiện chống ồn tự điều chỉnh và nghe nhạc tối đa 30 giờ khi bật chống ồn. | 11 phút 57 giây | 34,25 giây | Dùng lại bố cục. Đổi mẫu cần xác minh lại hình và thông số. Đã kiểm chữ Việt riêng. Chưa kiểm tại cửa hàng. |

Thời gian tính từ mốc khởi động chung đến khi nhận kết quả từng phiên, có chạy song song. Cả ba gói qua kiểm kê và cổng nghiệm thu độc lập. Dựng lại bảng hình trong các bản sao riêng trên cùng máy, cả ba khớp hash đã duyệt với tổng 84 mốc. Đánh giá hình theo mẫu và nghe riêng toàn bộ truyện. Trình duyệt phát hết ở 1×. Lượt đầu rơi 2 khung hướng dẫn và 1 khung tai nghe, lượt sau không rơi. Chưa thử máy khác hay đo khả năng làm theo của người dùng mới.

Đối chiếu [phím tắt Chrome](https://support.google.com/chrome/answer/157179?hl=vi), [thông số Sony Việt Nam](https://www.sony.com.vn/electronics/tai-nghe-choang-dau-tai-nghe/wh-1000xm5/specifications) và [ảnh phiên bản đen](https://www.bestbuy.com/product/sony-wh-1000xm5-wireless-noise-cancelling-headphones-black/6505727). [Bản ghi kiểm chứng](v2/fresh-agent-20261219.json) lưu mã job, revision và hash. MP4, tệp nguồn và nhật ký chi tiết ở máy sản xuất. Tra theo `v2/jobs/<job>/revisions/<revision>/variants/<variant>/` và `runs/fresh-check-1912/`.
