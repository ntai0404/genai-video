# Khảo sát 08–10 · Công cụ hỗ trợ sản xuất video

**Ngày 21/12/2026. Đã khảo sát 1/3 mục.**

Mục tiêu là trả lời ba câu hỏi cho từng công cụ. Người dùng giao được việc gì? Nhận lại sản phẩm nào? So với [genai-video V0.2.1](PRODUCT_CAPABILITY_MAP.md), công cụ giúp làm thêm việc gì hoặc tiết kiệm công đoạn nào?

Tiếp nối [khảo sát 01–07](SURVEY_CHECKLIST.md). Làm lần lượt theo thứ tự trong ảnh. Ảnh chỉ cho biết tên, chưa xác định chủ repo hay URL. **Các mục dưới đây là câu hỏi cần kiểm tra, chưa phải danh sách chức năng đã xác nhận.**

| Mục | Tên trong ảnh | Câu hỏi ưu tiên | Trạng thái |
| --- | --- | --- | --- |
| 08 | OpenMontage | Có thể biến tư liệu rời thành bản dựng có thể sửa tới mức nào? | Duyệt tay, ghép đúng 15 s [DOCX](survey/08/OpenMontage.docx) và [số đo](survey/08/evidence.json) |
| 09 | rea-video | Công cụ nhận dạng đầu vào nào, tạo được gì và cho sửa tới đâu? | Phân tích và dựng lại 2/2 bản [DOCX](survey/09/rea-video.docx) và [số đo](survey/09/evidence.json) |
| 10 | YouTube Automation Agent | Tự làm được những khâu nào từ ý tưởng tới gói video sẵn sàng để người dùng duyệt? | NOT_TESTED |

## Cách kiểm chứng chung

- [ ] Đối chiếu tên, tác giả, liên kết gốc, README và ví dụ. Lưu URL, phiên bản hoặc commit, giấy phép và ngày kiểm. Nếu có nhiều repo trùng tên, ghi các ứng viên và căn cứ phân biệt trước khi kết luận.
- [ ] Đọc mã trước khi chạy. Lần theo từng chức năng từ đầu vào, lệnh hoặc giao diện tới tệp đầu ra. Phân biệt chức năng được quảng bá, đã có mã, đã thực chạy và phần người dùng vẫn phải tự làm.
- [ ] Kiểm tra khả năng chạy trên máy hiện tại. Ghi phụ thuộc bắt buộc, tùy chọn, phần chạy local, phần gửi dữ liệu ra ngoài, tài khoản, khóa và chi phí.
- [ ] Chỉ thử bằng năng lực native và subscription hiện có cùng công cụ miễn phí chạy local. Không dùng tài khoản, khóa, quota AI ngoài hoặc dịch vụ tính phí. Nếu một nhánh phụ thuộc các dịch vụ này, ghi rõ điểm dừng và kiểm tra riêng phần độc lập còn dùng được.
- [ ] Chạy trong thư mục riêng dưới `runs/`. Phân biệt chạy nguyên bản, dùng một phần và mô phỏng cách làm bằng công cụ khác. Không dùng kết quả thay thế để xác nhận repo gốc đã chạy.
- [ ] Với mỗi đầu ra, mở và kiểm trực tiếp. Nếu có MP4, giải mã, xem ở 1×, đối chiếu nguồn, chữ, chuyển động và nghe tiếng nếu có. Ghi rõ nếu chỉ xem theo mốc hoặc nghe riêng. Nếu công cụ chỉ xuất kịch bản, timeline hay metadata, kiểm đúng đầu ra đó.
- [ ] Đo riêng thời gian thiết lập lần đầu, thời gian làm bài, số thao tác thủ công, thời gian sửa và tài nguyên sử dụng nếu đo được. Ghi UNKNOWN khi thiếu số liệu.
- [ ] Lưu lệnh, đầu vào, đầu ra hoặc lỗi và giới hạn. Giữ media, bản tải và log chi tiết tại máy. Không sửa framework, SPEC hay tích hợp vào luồng sản xuất trong đợt khảo sát.

## 08. OpenMontage

- [x] Xác định đối tượng sử dụng và công việc chính. Kiểm tra có nhận thư mục media, footage dài, lời kể hoặc yêu cầu bằng văn bản hay không.
- [x] Kiểm tra khả năng tìm đoạn phù hợp, chọn điểm cắt, sắp thứ tự và bám lời kể. Ghi ai thực sự đưa ra từng quyết định.
- [x] Kiểm tra khả năng giữ đúng tư liệu bắt buộc, bỏ đoạn thừa, xử lý clip trùng và báo rõ khi thiếu cảnh.
- [x] Xác định có xuất bản nháp, timeline sửa được, tệp cho trình biên tập khác hay MP4 hoàn chỉnh. Kiểm tra khả năng truy ngược về tệp gốc và thời điểm đã dùng.
- [x] **Bài thử dự kiến.** Đưa bốn clip ngắn gồm ba thao tác pha trà và một clip không liên quan vào thứ tự xáo trộn. Yêu cầu đoạn hướng dẫn 15 giây theo đúng trình tự. Kiểm xem công cụ có tự loại clip thừa và giữ đủ ba bước.
- [x] **Thử sửa.** Thay riêng đoạn rót trà. Ghi phần phải dựng lại, các cảnh bị ảnh hưởng và thời gian sửa.
- [x] Tổng kết công đoạn giảm được so với agent tự chọn và ghép tư liệu. Lưu kết quả tại `survey/08/audit.md`.

## 09. rea-video

- [x] Xác nhận chính xác cách viết `rea-video` và repo tương ứng. Không tự đồng nhất với một thư viện hoặc sản phẩm có tên gần giống.
- [x] Xác định người dùng cần đưa vào mô tả tự nhiên, dữ liệu, tài nguyên, mẫu hay mã nguồn. Kiểm tra có cần lập trình cho từng video.
- [x] Kiểm tra khả năng tạo bố cục, hình, chữ tiếng Việt, chuyển động, lời dẫn, âm thanh và phụ đề. Đánh dấu phần nào cần công cụ khác.
- [x] Xác định cách xem nháp, sửa nội dung, đổi thời lượng và xuất tệp. Kiểm tra nếu đổi khổ hình thì bố cục tự thích ứng hay phải làm lại.
- [x] **Bài thử dự kiến.** Dùng tiêu đề, ba ý ngắn và ảnh có sẵn để làm video 12 giây giải thích cách tiết kiệm pin điện thoại. Kiểm chính tả, dấu tiếng Việt, bố cục và thời gian đọc.
- [x] **Thử sửa.** Thay ý thứ hai bằng một câu dài hơn và thử xuất bản dọc. Kiểm chữ tràn, cắt ảnh và phần phải sửa tay.
- [x] So với cách dựng hiện hành, xác định phần có thể dùng lại cho nội dung mới và phần gắn cứng với mẫu. Lưu kết quả tại `survey/09/audit.md`.

## 10. YouTube Automation Agent

- [ ] Phân biệt các repo cùng tên bằng tác giả, ví dụ đầu ra và luồng chạy. Xác định có phải công cụ sản xuất video, quản lý kênh hay cả hai.
- [ ] Lập bảng từng khâu từ tìm chủ đề, nghiên cứu nguồn, viết kịch bản, chuẩn bị tư liệu, tạo giọng, dựng và phụ đề đến thumbnail, tiêu đề, mô tả, lịch đăng và phân tích hiệu quả.
- [ ] Với mỗi khâu, ghi đầu vào, kết quả cụ thể, điểm cần người duyệt và phụ thuộc bên ngoài. Xác định có thể dừng trước bước đăng và xuất gói local hay không.
- [ ] Kiểm cách lưu nguồn dẫn, xử lý thông tin thiếu, tránh tự bịa dữ kiện và tiếp tục công việc sau khi một bước lỗi.
- [ ] **Bài thử dự kiến.** Cung cấp tài liệu ngắn đã xác minh và yêu cầu một YouTube Short tiếng Việt 20 giây về lý do có năm nhuận. Kiểm nội dung, video, ảnh đại diện và metadata nào thực sự được tạo.
- [ ] **Thử sửa.** Đổi tiêu đề và một câu trong kịch bản. Kiểm phần nào tự cập nhật, phần nào cần làm lại và có giữ được bản trước không.
- [ ] Chỉ kiểm luồng đăng, đặt lịch và quyền tài khoản qua mã hoặc chế độ mô phỏng an toàn. Không kết nối kênh thật, tải lên, đặt lịch hay công bố. Ghi rõ phần chưa thử.
- [ ] Tổng kết mức tự động hóa và công việc người dùng còn phải thực hiện. Lưu kết quả tại `survey/10/audit.md`.

## Kết quả cần có trước khi đóng từng mục

Nếu repo thực tế phục vụ mục đích khác bài thử dự kiến, ghi rõ khác biệt và chọn bài thử đúng chức năng. Không ép một công cụ làm việc ngoài phạm vi của nó.

| Chức năng người dùng cần | Đầu vào và ví dụ | Đầu ra thực nhận | Tự động hay làm tay | Điều kiện, chi phí | Bằng chứng | Kết luận |
| --- | --- | --- | --- | --- | --- | --- |
| Điền một dòng cho mỗi chức năng | — | — | — | — | — | NOT_TESTED |

- [ ] Ghi rõ **dùng được ngay**, **dùng được một phần**, **chỉ đáng tham khảo** hoặc **chưa đủ căn cứ** cho từng repo.
- [ ] Gắn trạng thái bằng chứng cho từng nhận định. `VERIFIED` khi đã kiểm trực tiếp đúng nội dung, `INFERRED` khi còn suy luận và `NOT_TESTED` khi chưa thử. Đọc mã chỉ chứng minh mã có mặt. Ghi riêng lỗi, điểm bị chặn và phần bị loại khỏi phạm vi.
- [ ] So sánh cả ba với genai-video trên cùng tiêu chí chất lượng đầu ra, thời gian, công sức chỉnh sửa, khả năng tái sử dụng và phụ thuộc. Chỉ kết luận tiết kiệm thời gian khi có đối chứng cùng bài.
- [ ] Chốt câu trả lời ngắn cho người dùng về việc nên dùng công cụ nào, cho bài toán nào, và dẫn tới sản phẩm hoặc bằng chứng thực tế. Mọi đề xuất tích hợp để review riêng.

Dấu tích chỉ xác nhận đã thực hiện phép kiểm. Cập nhật bảng tiến độ đầu tệp sau từng mục.
