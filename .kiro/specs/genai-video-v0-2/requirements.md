# Requirements · genai-video V0.2

**Agent-agnostic, Skill-driven, Multi-engine Multimedia Production Workspace.** Người sáng tạo có thể giao một yêu cầu mới, chọn cách sản xuất phù hợp tài nguyên sẵn có và nhận media đã duyệt kèm nguồn tái dựng. Đây là yêu cầu tương lai. Baseline 77913bc và [SPEC V0.1](../genai-video/requirements.md) giữ nguyên.

## Căn cứ và thuật ngữ

- **VERIFIED** theo [review §§1–5, 9](../../../TECHNICAL_REVIEW.md), [khảo sát 01–07](../../../SURVEY_CHECKLIST.md), [Nhờ gió về trời](../../../integrated/lantern/README.md), [anime](../../../studies/01/README.md), [cảng cá](../../../studies/02/README.md), [social](../../../studies/03/README.md) và [benchmark](../../../studies/03/bench/README.md). Chỉ những mẫu và môi trường ghi trong đó đã được thử. Không có kết quả nghiệm thu V0.2.
- **INFERRED** là suy luận có căn cứ. **NOT_TESTED** là chưa đủ bằng chứng. Nhãn mô tả mức bằng chứng, tách khỏi kết quả kiểm tra. Lỗi tái hiện được là VERIFIED + FAIL.
- Workspace gồm hướng dẫn và tài nguyên độc lập môi trường. Skill mô tả một tác vụ. Job là một yêu cầu sản xuất. Brief là thỏa thuận nội dung và đầu ra. Shot là đoạn dựng. Cue là mốc sự kiện. Stem là đường tiếng riêng. Revision là phiên bản có thể truy vết. Master là tệp xuất cuối cho một biến thể.
- Trong các tiêu chí bên dưới, chủ thể mặc định là workspace gồm người hoặc agent thực thi skill. “Phải” là điều kiện nghiệm thu. Mốc số của phép thử chỉ áp dụng cho fixture đó.

## R1 · Skill và phát hiện năng lực

- **R1.1** Mỗi bước phải bàn giao bằng tài liệu, tài nguyên hoặc bằng chứng có thể đọc ngoài phiên gốc, không cần IDE, agent, họ model, nhà cung cấp hay renderer chỉ định.
- **R1.2** Mỗi skill phải nêu mục đích, đầu vào, điều kiện chạy, thao tác, đầu ra, cách kiểm, điều kiện dừng và phương án thay thế bằng văn bản có phiên bản.
- **R1.3** Trước khi dựa vào năng lực, phải kiểm tra mẫu đầu ra thật đúng loại, ghi môi trường, phạm vi, phiên bản nếu biết, thời điểm, kết quả và bằng chứng. Khi môi trường hoặc phạm vi thay đổi, phải xác minh lại phần liên quan.
- **R1.4** Nếu thiếu năng lực, phải thử đường tương đương đã được phép hoặc ghi BLOCKED kèm lý do. Không hạ yêu cầu bắt buộc khi chưa có quyết định đổi brief.
- **R1.5** Phải có cách làm tuần tự với một người hoặc agent. Khi có subagent, phải phân quyền theo shot, tách vùng ghi và chỉ định một đầu mối hợp nhất.

## R2 · Lựa chọn phương pháp và chi phí

- **R2.1** Với mỗi prompt phải đối chiếu nhu cầu với năng lực, chất lượng, quyền, chi phí, thời gian và phần cứng. Phải ghi đường chọn và lý do loại phương án khác. Ưu tiên AI native và quota sẵn có trong các phương án đáp ứng brief.
- **R2.2** Không được yêu cầu thuê bao bổ sung hoặc API AI tính phí ngoài. Nếu phát sinh chi phí ngoài hoặc phải chuyển dữ liệu ngoài phạm vi cho phép, phải dừng trước khi gọi và đưa ra lựa chọn hợp lệ.
- **R2.3** Khi không đọc được quota phải ghi UNKNOWN. Không suy ra miễn phí vô hạn hoặc chặn chỉ vì thiếu số liệu. Khi hết quota phải áp dụng R1.4.
- **R2.4** Phải cho phép thay công cụ, dùng media có quyền, xử lý local hoặc dựng thủ công nếu đáp ứng cùng tiêu chí. Không suy ra quyền truy cập từ tên công cụ.
- **R2.5** Mỗi job phải ghi lượt gọi theo loại và đường thực thi, số đo tài nguyên khả dụng, thời gian và phần không quan sát được. Không lưu khóa, token hoặc phiên đăng nhập.

## R3 · Tự do sáng tạo và profile giao

- **R3.1** Mỗi biến thể phải xác định từ brief tỉ lệ, kích thước, FPS hữu tỉ, thời lượng, định dạng, chất lượng, audio, phụ đề và sai số nghiệm thu. Phải ghi mặc định cho phần bỏ ngỏ.
- **R3.2** Nếu kích thước, FPS hoặc thời lượng không dương, mâu thuẫn hoặc không mã hóa được trên đường chọn, phải báo trường lỗi trước render và áp dụng R1.4. Không tự làm tròn sai cam kết.
- **R3.3** Phải cho phép chọn theo prompt thể loại, phong cách, số cảnh, bố cục, kỹ thuật và một hoặc nhiều engine. Phải chấp nhận cả một shot không chữ và montage nhiều lớp khi khả thi.
- **R3.4** Chỉ khi chọn đường V0.1 mới áp dụng nguyên bộ ràng buộc V0.1 gồm R1–R9 của phiên bản đó. Không nới gate cũ để thông qua phim V0.2.

## R4 · Storyboard, shot và timeline

- **R4.1** Storyboard phải liên kết ý bắt buộc với cảnh, shot, hành động, góc máy, continuity và cue. Timeline mỗi biến thể phải có ID ổn định, track, khoảng frame nguyên [in,out), tài nguyên và mốc audio theo sample khi có.
- **R4.2** Phải tính biên từ thời gian tuyệt đối, lấy hiệu hai biên để tránh trôi. Phải phát hiện khoảng rỗng, trùng hoặc hụt ngoài chủ ý, cho phép chồng lớp và khoảng nghỉ khai báo.
- **R4.3** Khi đổi độ dài cue phải liệt kê và cập nhật shot, phụ đề, diễn xuất, mix và mốc phụ thuộc trước khi dựng lại. Phải giữ phần không phụ thuộc.
- **R4.4** Trước khi dựng đủ chất lượng, phải duyệt storyboard hoặc animatic cùng tiếng nháp nếu có thoại. Nếu không duyệt được phải ghi lý do và dừng.
- **R4.5** Mỗi shot phải bàn giao nguồn, cách dựng, phiên bản nếu biết, thông số, media, mốc đầu cuối và bằng chứng tương thích với biến thể.

## R5 · Brief và tài nguyên

- **R5.1** Khi tiếp nhận prompt, phải ghi nguyên văn, mục tiêu, đối tượng, yêu cầu bắt buộc, vùng sáng tạo, ngôn ngữ, kênh, giới hạn sử dụng, ngân sách và điều kiện đạt. Nếu mâu thuẫn làm thay đổi mục tiêu, phải dừng phần phụ thuộc để làm rõ.
- **R5.2** Mỗi tài nguyên gồm cả font, footage và giọng phải có ID, nguồn, SHA-256 nội dung, phiên bản nếu có, quyền, phạm vi dùng và ghi công. Nếu quyền chưa rõ phải chặn phạm vi chưa được phép.
- **R5.3** Tài nguyên sinh trong phiên phải ghi xuất xứ và phạm vi được phép riêng. Không mặc định có quyền phân phối hoặc thương mại chỉ vì tạo được.

## R6 · Tiếng Việt và âm thanh theo yêu cầu

- **R6.1** Khi yêu cầu voice-over hoặc dialogue tiếng Việt, phải có kịch bản UTF-8, take theo người nói và lượt lời. Phải nghe đối chiếu từ, thanh điệu, nhịp và cảm xúc với brief trước khi mix.
- **R6.2** Khi có thoại, BGM hoặc SFX phải tách nguồn tiếng được yêu cầu, ghi cue, mức trộn và xử lý che lời, xuất đúng profile và nghe lại bản cuối.
- **R6.3** Khi có phụ đề phải kiểm chữ, dấu, người nói nếu cần, vùng hiển thị và mốc theo cue đã duyệt với sai số trong profile. Phải cho phép phụ đề độc lập giọng, gắn hình hoặc tệp rời theo brief.
- **R6.4** Khi yêu cầu im lặng hoặc chỉ nhạc phải dựng được không cần TTS. Không tự thêm thoại, nhạc, hiệu ứng hay chữ.
- **R6.5** Khi có diễn miệng theo giọng, phải kiểm khoảng nghỉ trên stem riêng và trạng thái miệng trên hình theo ngưỡng đã ghi. Không áp dụng cho lời dẫn ngoài hình.
- **R6.6** Nếu stem cần nghe bị câm, thiếu hoặc sai cue ngoài dung sai, phải từ chối kết quả và yêu cầu sửa trước khi giao.

## R7 · Ranh giới mở rộng

- **R7.1** Phải ghi riêng sinh video native, animation 3D, lip-sync cấp âm vị và chuyển động chân thực nâng cao là hướng mở rộng, mặc định NOT_TESTED.
- **R7.2** Nếu có công cụ phù hợp, chỉ được thử nghiệm trong phạm vi được phép và phải ghi bằng chứng theo môi trường, không tự nâng thành tính năng đã hỗ trợ.
- **R7.3** Không được dùng ảnh tĩnh, rig 2D, khớp biên độ hoặc sync mux làm bằng chứng thay thế cho bốn năng lực trên.
- **R7.4** Nếu prompt bắt buộc một năng lực mở rộng chưa được nghiệm thu, phải nêu giới hạn, đề nghị phương án thay thế và chờ quyết định đổi yêu cầu hoặc ghi BLOCKED.
- **R7.5** Không được bắt job thông thường cài đặt hay kiểm thử phần mở rộng không liên quan.

## R8 · Chỉnh sửa và revision

- **R8.1** Phải định danh revision bằng dấu vân tay của brief, skill, storyboard, timeline, tài nguyên, mã, font, stem, cấu hình và công cụ liên quan.
- **R8.2** Nếu đầu vào thay đổi trong lúc dựng hoặc sau duyệt phải loại phê duyệt cũ khỏi luồng giao và lưu lịch sử.
- **R8.3** Mỗi quyết định duyệt phải gắn revision, phạm vi, người hoặc vai trò duyệt, mốc quan sát, phát hiện cụ thể và kết quả.
- **R8.4** Khi thiếu bằng chứng xem hoặc nghe bắt buộc phải ghi chưa hoàn tất và chặn giao.
- **R8.5** Khi chỉ thay BGM không chi phối hình, phải cho phép dùng lại hình có dấu vân tay thành phần không đổi, nhưng phải kiểm lại mix và master mới.
- **R8.6** Phải giới hạn sửa tự động theo ngân sách job, ghi nguyên nhân và kết quả từng lượt, dừng khi hết lượt mà lỗi còn tồn tại.

## R9 · Hai lớp QA

- **R9.1** Với từng master, phải có báo cáo kỹ thuật đọc được bằng máy về stream, giải mã toàn bộ, thời lượng, kích thước, FPS, codec, chất lượng theo profile, frame bất thường và khi áp dụng có loudness, true peak, câm, sync, phụ đề.
- **R9.2** Phải có đánh giá nghệ thuật riêng trên master về nội dung, cảm xúc, nhận diện, diễn xuất, chuyển động, chữ, điểm cắt và độ rõ tiếng theo brief, ghi phạm vi thực sự đã xem và nghe.
- **R9.3** Phải tách hai quyết định. Điểm số, nhận xét trống nghĩa hoặc kết quả tự động không thay cho duyệt nghệ thuật.
- **R9.4** Mỗi nhận định phải có nhãn VERIFIED, INFERRED hoặc NOT_TESTED, nguồn và phạm vi. Kết quả PASS, FAIL, BLOCKED hoặc N/A phải ghi riêng. N/A cần lý do không áp dụng.
- **R9.5** Chỉ được giao khi mọi kiểm tra bắt buộc có bằng chứng VERIFIED đạt PASS, cả hai lớp duyệt đúng revision và hash master, quyền và manifest hợp lệ.
- **R9.6** Nếu không thực hiện được phép kiểm bắt buộc phải ghi NOT_TESTED và BLOCKED, không tự chuyển N/A.

## R10 · Bàn giao và bảo toàn baseline

- **R10.1** Mỗi gói phải có manifest liên kết master từng biến thể, hash, revision, nguồn được phép, brief, storyboard, timeline, stem, phụ đề nếu có, báo cáo, nhật ký năng lực, quyền, giới hạn và hướng dẫn dựng lại.
- **R10.2** Phải tách trạng thái ghi của job, phiên bản và biến thể khỏi V0.1. Không ghi đè đầu ra đã duyệt.
- **R10.3** Nếu tham chiếu V0.1 phải dùng nguồn chỉ đọc. Không sửa SPEC, test hoặc tiêu chí cũ để né lỗi.
- **R10.4** Trước nghiệm thu phải build sạch từ lockfile, chạy regression V0.1 và hai lượt render cùng đầu vào theo R8.5 của V0.1 trong vùng riêng, kiểm diff baseline.

## R11 · Kiểm thử âm tính

- **R11.1** Phải thử stem câm, frame đen, crop mất chi tiết bắt buộc, sai hash, thiếu timeline hoặc cue, subtitle cũ, sai lệch tiếng, lỗi encoder và thiếu bằng chứng.
- **R11.2** Mỗi lỗi phải chỉ ra phép kiểm, đầu vào liên quan và hành động khắc phục. Không công bố bản lỗi kể cả khi tệp đã tồn tại.
- **R11.3** Phải có đối chứng cho im lặng, màn đen và cảnh tĩnh chủ ý, tránh báo lỗi chỉ vì không có chuyển động hoặc âm thanh.
- **R11.4** Khi cùng input tạo master khác byte phải ghi nhận khác biệt và kiểm lại bản mới. Nếu tệp đã duyệt bị thay thế phải chặn giao.

## R12 · Lặp lại và tổng quát hóa

- **R12.1** Phải liệt kê đầu vào được ghim, cách tái lập và phụ thuộc còn thiếu, không dựa vào thư mục tạm của phiên trước.
- **R12.2** Phải phân biệt phép hồi quy trên mẫu lịch sử với nghiệm thu từ prompt mới.
- **R12.3** Sau khi đóng băng workflow, phải kiểm thử đầu cuối từ ít nhất hai prompt mới độc lập có nhu cầu khác nhau. Không được tái dùng nguyên mẫu, kịch bản, bố cục mang tính nhận diện, timeline, asset chủ đạo hoặc master PoC để giả lập. Phải có đối chiếu nguồn và lý do chứng minh tính mới.
- **R12.4** Phải ghi hash chính xác của master đã duyệt. Không đòi kết quả giống từng byte giữa các môi trường nếu vẫn đạt tiêu chí đầu ra và duyệt lại.
