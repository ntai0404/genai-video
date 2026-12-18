# Hồi âm · Hai cách dàn dựng một nhịp diễn anime

## Quyết định đóng nghiên cứu ngày 18/12/2026

| Phạm vi | Trạng thái | Căn cứ |
|---|---|---|
| Nghiên cứu anime-study | **CLOSED** | Hoàn tất hai phương pháp theo [kế hoạch](PLAN.md), đối chiếu độc lập và kiểm tra hồ sơ lưu trữ. Dừng tại hai bản hiện có. |
| Production | **FAIL** | Cả A và B đều trượt tiêu chí chuyển động. Không duyệt bàn giao sản phẩm. |
| Audiovisual QA | **BLOCKED** | Hai phiên đã phát đủ ở 1× nhưng chỉ xem được chuỗi hình và nghe riêng âm thanh. Còn thiếu đánh giá hình và tiếng đồng thời, liên tục ở tốc độ thường. |
| GPT Image kết hợp chỉnh sửa ảnh và nội suy khung hình | **EXPERIMENTAL** | Có thể chọn để thử ý đồ diễn và sửa một số pha chuyển động. Không đưa vào quy trình bắt buộc của V0.2.1. |

## Kết quả so với mục tiêu

**Chưa đạt chất lượng đoạn chuẩn.** Cả hai bản kể được một biến chuyển cảm xúc mà không cần lời. Cảnh gây mất thuyết phục nhất là lúc cá rời mặt nước và đổi hướng cánh. Bản B có một số chuyển động liên tục hơn. Cả hai vẫn thiếu sự tương tác giữa nhân vật, môi trường và máy quay như trong [đoạn 20,50–26,50 giây của Imagination](https://www.youtube.com/watch?v=Mp3vtjlz07Q&t=20s) do [Kyoto Animation](https://www.kyotoanimation.co.jp/company/cm/imagination/) thực hiện. Không duyệt phát hành, không nâng tuyên bố năng lực của V0.2.1.

## Cách xem

Tại máy, mở **runs/anime-study/watch.html** để phát liên tiếp đoạn chuẩn, A rồi B ở tốc độ thường. Hai bản thử nằm ở **runs/anime-study/A.mp4** và **B.mp4**. Trang xem và bản cắt tham chiếu chỉ ở máy thực nghiệm. Khi đọc từ Git có thể đối chiếu [phân tích và tiêu chí trước khi dựng](PLAN.md), [phiếu A](A.md), [phiếu B](B.md), [nhật ký thời gian, giới hạn và cách dựng](NOTES.md) cùng [hash và bằng chứng phát](evidence.json).

## Nhận xét của người dựng

| Tiêu chí | Bản A, chọn và giữ từng hình vẽ | Bản B, thêm nội suy có chọn lọc và một tư thế mới |
|---|---|---|
| Nét, hình khối và nhận diện | Tóc đồng, trâm trăng và cổ áo cho phép nhận ra nhân vật ngay sau cú cắt. Đến góc nghiêng khoảng 3,4 s, trâm biến mất dù vẫn thấy phần tóc bên tai. | Giữ được thiết kế chính. Mắt, mép tóc và nếp áo có lúc mềm đi giữa hai tư thế. Trâm vẫn mất theo hình gốc. |
| Diễn xuất | Từ 1–3 s, nhắm mắt, ngẩng lên rồi mới mỉm cười. Khoảng lặng trước nụ cười có ích. Lúc nhận ra tín hiệu, ít thấy hơi thở hay đổi lực ở vai. | Cằm và mí chuyển nhỏ hơn, nụ cười nở dần. Vẫn là cùng diễn xuất. Nội suy không bổ sung động cơ hay hành động mới. |
| Chuyển động | Tóc văng sang trái, bật sang phải rồi hạ. Từ 5 s, cá đổi dáng cánh thành từng nấc lớn. Kết thúc khi dáng bay gần như đứng lại. | Đầu và cổ chuyển liền hơn. Dáng dang ngang ở 5,25 s sửa một khoảng hở nhưng thân, nước và đầu cánh chưa cùng một chuyển động có trọng lượng. |
| Góc máy, ánh sáng và phối lớp | Ánh xanh phản lên đầu ngón tay khá rõ. Sang mặt, ánh phản yếu, mưa gần như đứng yên. Từ phòng ra biển lúc 4,25 s đổi thẳng từ cửa sổ mưa sang trời sao. | Cùng bố cục. Đường nhìn đúng nhưng không có vận động tiền cảnh nối hai không gian như cú che ống kính trong phim chuẩn. Màu và hướng nhìn làm phần lớn công việc. |
| Nhịp và âm | Điện báo đáp vào 0,5 s, mưa nhường chỗ cho nhạc, cú mở nhạc giúp đổi cảnh. Pha dang cánh sau đó hụt lực so với âm. | Dùng cùng tiếng. Chuyển động chi tiết hơn ở vài đoạn, nhạc vẫn gánh phần lớn cao trào. Chưa thể duyệt cảm giác xem nghe đồng thời. |

Đây là so sánh thành phẩm trên cùng đề bài. B dùng thêm một hình sửa và thời gian phơi hình khác, nên chênh lệch không đo riêng hiệu quả của mô hình nội suy. Đoạn chuẩn có hai nhân vật đối đáp. Thử nghiệm chỉ chọn một nhân vật và không thoại, đã ghi trước trong kế hoạch. Không thể lấy kết quả này để xác nhận diễn xuất đối thoại, cảnh dài hoặc sản xuất hàng loạt.

## Kết quả xem độc lập

Reviewer AI ở phiên mới, không tham gia sản xuất. Trong thư mục mù chỉ có sen.mp4 (B), mai.mp4 (A), ref.mp4 (chuẩn) và lệnh phát. Không cho biết cốt truyện, hướng xử lý, ý kiến của người dựng hay khóa tên. Đã so lại hash với bản xuất. Kết luận độc lập là **cả hai FAIL, B gần chuẩn hơn về chuyển động**.

Trước khi xem hình chuẩn, reviewer đọc được nữ trực ca nhả cần điện báo trong mưa, ánh lam, ngạc nhiên, cười rưng rưng rồi quay nhìn cá đuối sáng tung lên như hồi đáp. Chưa rõ cô gọi cá hay nhận tin nó về. Như vậy quan hệ tín hiệu và cảm xúc đọc được, thông tin cụ thể về lời đáp vẫn mơ hồ.

| Hạng mục của reviewer | Mai · A | Sen · B |
|---|---|---|
| Nét, khối và nhận diện | PASS, nét tóc rõ hơn lúc xoay | PASS, hình mặt, phụ kiện và chất kim loại rõ |
| Cảm xúc và hành động | PASS, nụ cười giữ lâu hơn | PASS, mắt, môi và nụ cười dễ đọc từ 1,5 đến 2,9 s |
| Chuyển động | **FAIL**. Vai và tóc nhảy pha 3,4–3,8 s. Cá và bọt nước đổi nấc 4,54–5,75 s, rõ ở 5,21 và 5,54 s. | **FAIL**. Tóc nhòe chồng nét 3,54–3,75 s. Cánh phải bật từ cuộn lên sang hạ xuống 5,58–5,63 s. |
| Dẫn mắt, không gian, ánh sáng, dựng | PASS, hướng nhìn nối cảnh, mắt bớt ướt đột ngột lúc đổi góc 3 s | PASS, cùng điểm mạnh và chỗ hụt khi đổi góc |
| Nhịp và âm đồng thời | BLOCKED | BLOCKED |

Reviewer nghe riêng được tiếng mưa, chuông, piano và khoảng lắng trước khi nhạc mở. Trong đoạn chuẩn tóc tiếp tục văng sau vai, ruy băng và đồ chơi còn chuyển động sau khi nhân vật mở tay. Đây là khác biệt quan trọng so với các lớp bị dừng cùng lúc ở phim thử. Đã kiểm lại trực tiếp các mốc reviewer nêu trên hai MP4, lưu A-issues.jpg và B-issues.jpg ở thư mục thực nghiệm. Khác biệt trong đánh giá nhận diện và chiều sâu được giữ nguyên giữa hai người đánh giá. Cả hai cùng thấy lỗi chuyển động đủ để loại.

**Giới hạn phép xem.** Cả hai phiên đều phát trọn video ở 1× với luồng tiếng bật. Cả hai chỉ tiếp nhận chuỗi hình từ trình phát và nghe riêng toàn bộ tiếng. Chưa có đánh giá bằng trải nghiệm nhìn và nghe liên tục đồng thời ở tốc độ thường. Vì thế phần này chưa nghiệm thu. Lỗi quan sát được ở chuyển động vẫn đủ căn cứ để kết luận FAIL trên tiêu chí đó.

## Giá trị sử dụng và điểm dừng

- A mất khoảng 7 phút 10 giây từ khi sinh hình tới bản xuất, dùng năm lượt ảnh native, gồm một lượt sửa cảnh biển. Phù hợp duyệt màu, ý đồ diễn và bản dựng thử có tiếng. Đừng dùng các tấm hình đẹp để cam kết chất lượng hoạt họa cuối.
- B dùng lại tài sản A, tốn thêm khoảng 2 phút 52 giây, một lượt sửa ảnh và nội suy cục bộ. Hữu dụng khi chuyển động nhỏ và còn thấy cùng đường nét. Phải xem lại mí, lọn tóc, chỗ bị che khuất và điểm đảo chiều. Sửa một tư thế đến 5,33 s vẫn chưa giải quyết lần đảo cánh kế tiếp.
- Nếu cần dùng lại, ưu tiên giữ bảng diễn cùng góc máy để duyệt sắc thái, phối tiếng theo hành động và thử mù trước khi giải thích cốt truyện. Phần còn thiếu là chỉ đạo đường đi và quán tính riêng cho tóc, vai, từng vây, bọt nước và ánh sáng, cùng khả năng giữ chúng qua cú cắt. Tự nội suy toàn ảnh chưa giải được vấn đề này trong bài thử.

**Chưa chứng minh được** khả năng duy trì chất lượng chuyển động ngang đoạn chuẩn khi đổi hướng hoặc bị che khuất, giữ diễn xuất nhất quán qua cảnh dài, thực hiện đối thoại nhiều nhân vật hay lặp lại kết quả trên nhiều phim. Bản B đổi cả hình trung gian và thời gian giữ hình nên chưa thể tách riêng mức cải thiện do nội suy. Kết luận giới hạn ở hai bản thử này.

## Kiểm tra lưu trữ trước khi đóng

- Đối chiếu [hồ sơ tại e6fc272](https://github.com/ntai0404/genai-video/tree/e6fc272bb094bb7e36f662e4b182eaee3dc0afc9/v2/anime-study) với gói nội bộ. Cả 43 tệp qua kiểm CRC. 14 tệp nguồn và tài liệu khớp Git sau khi chuẩn hóa xuống dòng. 29 tệp phim, hình, âm thanh, danh sách dựng và bằng chứng khác khớp từng byte với bản tại máy.
- Cả 13 mục trong [evidence.json](evidence.json) khớp SHA-256 và kích thước. Đã kiểm đầu vào của [sáu lượt sinh và sửa hình](prompts.json), các tệp được dùng trong hai danh sách dựng, ba WAV và sáu nhật ký phát của người dựng cùng reviewer. Cả hai MP4 giải mã hết, đúng thông số và hash luồng âm đã lưu. Việc kiểm tra này không thay đổi kết quả QA.
- Giữ nguyên `runs/anime-study/Hoi-am-internal.zip` tại máy, SHA-256 `05c02df93c2e6a9ed0973880917d6030514221ef2f792335e37e81758f3f7e6d`. ZIP lưu trạng thái trước quyết định đóng case. Git giữ hồ sơ và mã nguồn. Phim chuẩn, trang xem và bản cài RIFE kèm trọng số ở máy thực nghiệm, ngoài ZIP. Chỉ clone Git sẽ thiếu media của lần thử.
