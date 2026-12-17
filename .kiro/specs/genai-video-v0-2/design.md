# Thiết kế · genai-video V0.2

**Agent-agnostic, Skill-driven, Multi-engine Multimedia Production Workspace.**
Tài liệu này mô tả kiến trúc thực thi requirements R1–R12. Không chứa code, schema triển khai hay lựa chọn thư viện cố định. Mọi tên công cụ chỉ là ví dụ minh họa. Đây là thiết kế đề xuất (INFERRED). Khả năng thay môi trường cần được kiểm thử. [Requirements](requirements.md) là chuẩn nghiệm thu.

---

## D1 · Tổng quan kiến trúc

_Áp dụng R1, R2, R3_

Workspace V0.2 tổ chức thành ba lớp độc lập:

1. **Skill layer** — Tập tài liệu văn bản mô tả từng tác vụ (phát hiện năng lực, brief, storyboard, dựng shot, trộn âm thanh, QA, bàn giao). Skill không phụ thuộc engine hay agent. Người hoặc agent đọc skill để thực thi.
2. **Contract layer** — Tập tệp dữ liệu di động (brief, timeline, manifest, QA report) làm giao diện giữa các bước. Mỗi tệp có thể đọc ngoài phiên gốc (D2).
3. **Evidence layer** — Nhật ký năng lực, fingerprint, QA kỹ thuật, QA nghệ thuật và handover manifest. Lưu trữ bằng chứng riêng với trạng thái job.

V0.1 không thay đổi. Khi một job chọn đường V0.1, toàn bộ ràng buộc V0.1 áp dụng nguyên bộ (R3.4). V0.2 job lưu ở cây thư mục riêng, không chia sẻ trạng thái ghi với V0.1 (R10.2).

---

## D2 · Hợp đồng tệp di động

_Áp dụng R1.1, R4.1, R4.5, R5.1, R5.2, R8.1, R10.1_

Mỗi job có bốn tệp dữ liệu chính, định dạng UTF-8 đọc được độc lập. Mỗi tài liệu có schemaVersion, jobId, revision và variantId khi áp dụng. Không hiểu phiên bản thì dừng. Đường dẫn tương đối trong job, từ chối thoát thư mục kể cả qua liên kết.

**brief.json** ghi prompt nguyên văn, mục tiêu, đối tượng, ngôn ngữ, kênh phát, mọi ràng buộc kỹ thuật (tỉ lệ, kích thước, FPS hữu tỉ, thời lượng, codec, chất lượng, cấu hình từng stem, sample rate, kênh, ngôn ngữ, phụ đề rời hoặc gắn hình, dung sai và ngưỡng đo), vùng sáng tạo, giới hạn sử dụng, ngân sách sửa và lượt AI, và điều kiện đạt. Trường bỏ ngỏ phải ghi giá trị mặc định đã chọn kèm lý do. Khi có mâu thuẫn làm thay đổi mục tiêu, job dừng chờ làm rõ (R5.1).

**timeline.json** — Bảng mốc dựng. Mỗi shot có ID ổn định, track, khoảng frame nguyên `[in, out)` ở FPS của biến thể, danh sách tham chiếu tài sản, cue audio theo sample nếu có. Biên tính từ thời gian tuyệt đối. Duration là hiệu hai biên liên tiếp để tránh tích lũy sai số (R4.2). Phát hiện khoảng rỗng, trùng và hụt ngoài khai báo.

**asset-manifest.json** — Mỗi tài sản có ID, đường dẫn local, SHA-256 nội dung, nguồn, phiên bản nếu có, giấy phép hoặc "rights-unknown", phạm vi dùng (internal/distribution), ghi công. Tài sản sinh trong phiên ghi thêm trường `session-generated: true` và phạm vi không mặc định là distribution (R5.2, R5.3).

**capability-log.json** — Mỗi lần thử ghi loại năng lực, môi trường, phiên bản nếu đọc được, thời điểm, phạm vi, evidenceLevel và verdict theo D7, mẫu đầu ra hoặc lỗi, lý do và ngày hết hiệu lực nếu biết (R1.3, R2.5).

---

## D3 · Skill và phát hiện năng lực

_Áp dụng R1.2, R1.3, R1.4, R2.1, R2.4, R7_

Mỗi skill là một tệp Markdown có phiên bản, ghi mục đích, đầu vào bắt buộc, điều kiện chạy, thao tác, đầu ra, cách kiểm (pass condition), điều kiện dừng (khi nào không tiếp tục), và phương án thay thế nếu công cụ ưu tiên không có. Skill không phải code và không gắn với một agent hay provider.

**Phát hiện trước khi dùng.** Trước khi dựa vào một năng lực trong job, skill phát hiện yêu cầu tạo một sample đầu ra thực tế đúng loại (ảnh, âm thanh, clip ngắn). Kết quả ghi vào capability-log.json. Khi môi trường hoặc phạm vi thay đổi, phần liên quan phải xác minh lại (R1.3).

**Đường thay thế.** Nếu năng lực ưu tiên FAIL hoặc BLOCKED, skill chỉ ra đường tương đương đã được phép (AI native khác, xử lý local, media có quyền). Nếu không có đường hợp lệ, job ghi BLOCKED kèm lý do, không hạ ràng buộc brief mà chưa có quyết định đổi yêu cầu (R1.4). Sinh video native, animation 3D, lip-sync âm vị và chuyển động chân thực nâng cao là hướng mở rộng, mặc định NOT_TESTED. Chỉ thử trong phạm vi được phép và không tự nâng thành tính năng sản xuất (R7.1–R7.5).

### Chọn đường theo từng prompt (R1.5, R2.1–R2.5, R3.1–R3.3)

1. Phân loại bắt buộc, tùy chọn và cấm theo variant. Kiểm FPS, kích thước, tỉ lệ hiển thị, thời lượng dương, giới hạn encoder và các ngưỡng theo đơn vị của profile. Ví dụ, chiều rộng lẻ không mặc nhiên sai, nhưng phải đổi đường nếu codec yêu cầu số chẵn. Không đặt preset toàn cục.
2. Trước cả phép thử, loại đường vượt quyền dữ liệu, chi phí hay tài nguyên. Chỉ dùng mẫu được phép, ưu tiên tái sử dụng bằng chứng cùng môi trường và phạm vi còn hiệu lực. Tên model không phải bằng chứng. Không tiêu quota nếu chưa được phép. Cấm ghi credential. Ghi lượt theo loại, native/local/ngoài, thời gian, quota và tài nguyên quan sát được hoặc UNKNOWN.
3. Trong các đường khả thi ưu tiên native đã có, xét độ phù hợp, ngân sách, thời gian và khả năng sửa. Lưu lựa chọn từng shot, phương án bị loại và lý do. Không đọc được quota khác với hết quota. Khi hết quota hoặc lỗi, thử đường tương đương trong ngân sách. Không còn cách hợp lệ thì BLOCKED. R7 bắt buộc nhưng ngoài phạm vi thì chờ đổi brief.
4. Một người có thể chạy tuần tự. Nếu chia việc, mỗi tác nhân nhận bản brief đóng băng, quyền tối thiểu và vùng ghi riêng cho shot. Đầu mối duy nhất kiểm ID, digest và mốc rồi hợp nhất. Không có scheduler, plugin hay dịch vụ điều phối bắt buộc.

## D4 · Luồng sản xuất

_Áp dụng R3, R4, R5, R6_

```
Brief → Phát hiện năng lực → Storyboard/Animatic → Duyệt animatic
   → Timeline → Tạo tài sản theo shot → Trộn âm thanh
   → Fingerprint → Render master → QA kỹ thuật → QA nghệ thuật
   → Duyệt cuối → Handover
```

**Storyboard và animatic.** Mọi job duyệt storyboard hoặc animatic, kèm tiếng nháp nếu có thoại trước khi render đầy đủ. Nếu không duyệt được phải ghi lý do và dừng (R4.4).

**Shot độc lập.** Mỗi shot dựng từ brief, khoảng frame, tài sản và cue trong timeline. Shot có thể dùng engine khác nhau. Không engine nào là mặc định bắt buộc. Mỗi shot bàn giao nguồn, cách dựng, thông số và bằng chứng (R4.5).

**Tiếng Việt.** Khi brief yêu cầu voice-over hoặc dialogue, kịch bản phải ở UTF-8 theo lượt lời. Phải nghe đối chiếu từ, thanh điệu, nhịp và cảm xúc trước khi mix. Chỉ khi nhân vật diễn miệng theo lời mới đo năng lượng trên voice stem để kiểm trạng thái miệng lúc nghỉ so với ngưỡng brief (R6.1, R6.5). Stem câm bị từ chối (R6.6). BGM, SFX và phụ đề đều theo yêu cầu, không tự thêm (R6.4).

**Bàn giao trung gian.** storyboard.md ánh xạ từng ý bắt buộc sang shotId, hành động, cỡ cảnh, hướng nhìn, dấu hiệu nhận diện, ánh sáng, cue và điểm nối. `shots/<id>/shot.json` ghi engine hoặc cách thủ công, phiên bản, lệnh/thao tác, file nguồn, seed, media và kiểm tra biên. Nhận ảnh, chuỗi frame, clip, bản dựng editor hoặc lớp đồ họa. Kiểm profile, màu, alpha, đầu cuối và quyền trước khi ghép. Không chạy mã trong prompt hoặc asset chưa được tin cậy. Quyền chưa rõ chặn đúng phạm vi sử dụng ngay trước khi dùng, kiểm lại khi giao.

**Âm thanh.** Với mỗi lượt ghi cueId, speakerId, takeId, text, rate, sample đầu/cuối, ngôn ngữ và bản duyệt nghe. Chốt take trước khi khóa thời gian. Giữ riêng thoại, nhạc, hiệu ứng được đặt, gain, pan và giảm nhạc dưới giọng khi cần. Không yêu cầu nguồn không đặt. Phụ đề dẫn cueId hoặc mốc riêng, ngôn ngữ, ký tự gốc, layout và vùng an toàn từng biến thể. Kiểm chính tả, dấu, font thực sau encode và timing bản rời hoặc bản gắn. Nếu im lặng, không có bước tạo tiếng.

## D5 · Tính toán thời gian và tránh sai số tích lũy

_Áp dụng R4.1, R4.2, R4.3_

Tất cả biên shot lưu dưới dạng frame nguyên tuyệt đối tại FPS của biến thể. Duration tính là `out - in`, không tích lũy từ duration trước. Cue âm thanh lưu theo sample tại sample rate cố định của stem đó. Quy đổi frame→sample và ngược lại chỉ để chiếu mốc, không ghi đè mốc gốc. Với thời gian t giây hữu tỉ không âm, FPS p/q và sample rate S, làm tròn gần nhất, nửa đơn vị lên, dùng phép tính hữu tỉ.

```
frame(t)  = floor(t * p/q + 1/2)
sample(t) = floor(t * S + 1/2)
```

Với 100 đoạn liên tiếp dài 0,1 s ở 24000/1001, biên cuối là 240 frame thay vì 200 nếu cộng từng đoạn đã làm tròn. Cue gốc 48 kHz cộng 300 ms tăng 14.400 sample. Không dựa vào frame đã làm tròn để suy ngược sample. Từ chối in âm, out ≤ in, ID trùng, tham chiếu thiếu và tổng thời gian ngoài dung sai. Kiểm phủ theo track, đánh dấu khoảng nghỉ và transition. Track được phép chồng không bị tính hai lần.

Khi đổi độ dài cue, timeline ghi danh sách shot, phụ đề, cue mix và điểm diễn phụ thuộc. Phần không phụ thuộc giữ nguyên. Phần phụ thuộc cần dựng lại và duyệt trước khi render (R4.3).

---

## D6 · Revision và vô hiệu hóa phê duyệt

_Áp dụng R8_

**Fingerprint.** Mỗi đầu vào được băm SHA-256 theo byte. Lập danh sách (vai trò, ID, đường dẫn tương đối, digest) duy nhất, sắp theo khóa UTF-8, mã hóa mảng chuỗi JSON UTF-8 không khoảng trắng rồi băm SHA-256. Bao gồm brief, bản skill, storyboard, timeline, manifest tài sản và quyền, file tài nguyên, font, take, stem, mix, script, phiên bản, cấu hình công cụ, seed và lựa chọn đủ tái dựng. Không băm đệ quy chính fingerprint, QA hay master vào input. Tính cả dấu vân tay từng phần theo đúng phụ thuộc. So lại trước và sau dựng, khi duyệt và ngay trước giao. Sai khác làm revision cũ mất hiệu lực, giữ lịch sử (R8.1–R8.2).

Mỗi quyết định duyệt gắn revision ID, fingerprint, phạm vi, vai trò duyệt, mốc quan sát thực tế (timecode xem, khoảng sample nghe), phát hiện cụ thể, và kết quả PASS/FAIL/BLOCKED (R8.3). Thiếu bằng chứng xem hoặc nghe → ghi "review incomplete", chặn giao (R8.4).

Khi chỉ thay BGM không chi phối hình, visual fingerprint thành phần giữ nguyên. Cho phép dùng lại hình đã duyệt nhưng phải kiểm lại mix và master mới (R8.5). Số lượt sửa tự động bị giới hạn theo ngân sách brief. Hết lượt mà lỗi còn tồn tại thì dừng và ghi (R8.6).

**Trạng thái.** Mỗi job có `revisions/<id>/variants/<id>/` và lịch sử quyết định. DRAFT → PLANNED → PREVIEW_APPROVED → RENDERING → REVIEW → APPROVED → DELIVERED. DRAFT sang PLANNED cần brief khả thi và quyền đủ. PREVIEW_APPROVED cần D4. RENDERING ghi tạm theo lần thử, kiểm mã thoát trước khi vào REVIEW. APPROVED cần D7, DELIVERED cần D8. Lỗi kiểm chứng tạo NEEDS_EDIT hoặc BLOCKED. Khi sửa, tạo revision kế tiếp từ phần hợp lệ, trừ ngân sách sửa, quay lại bước đầu tiên bị ảnh hưởng. Không công bố tệp dở. Một biến thể bắt buộc thiếu duyệt chặn giao cả gói.

## D7 · QA kỹ thuật và QA nghệ thuật

_Áp dụng R9_

Hai báo cáo độc lập, hai quyết định riêng.

**technical.json** kiểm stream hợp lệ, giải mã toàn bộ thành công, thời lượng, kích thước frame, FPS đo được, codec, chỉ số chất lượng theo profile brief, frame bất thường (đen, đứng hình ngoài chủ ý). Khi có audio, đo loudness (LUFS), true peak (dBTP), im lặng bất thường, lệch sync. Kiểm phụ đề bất kể có audio hay không. Mỗi mục ghi giá trị, kỳ vọng, đơn vị, dung sai, verdict và nguồn đo (R9.1, R9.6).

**artistic.md** đánh giá nội dung và cảm xúc từng shot, nhận diện nhân vật, diễn xuất, chuyển động, chữ ở kích thước đích, điểm cắt, độ rõ tiếng. Ghi phạm vi đã xem và nghe thực tế. Điểm số hoặc nhận xét trống không thay cho quyết định duyệt (R9.2, R9.3).

Mọi nhận định dùng nhãn **VERIFIED / INFERRED / NOT_TESTED** và ghi nguồn, phạm vi. Kết quả PASS / FAIL / BLOCKED / N/A ghi riêng. N/A cần lý do không áp dụng (R9.4). Chỉ giao khi tất cả kiểm tra bắt buộc có VERIFIED PASS, cả hai lớp duyệt khớp đúng revision và hash master (R9.5).

**Quy tắc QA.** Đo lệch bằng cách so cửa sổ có tín hiệu của từng stem với audio giải mã quanh cue kỳ vọng, lưu độ tin cậy, dấu và sai số theo sample. Cửa sổ tìm kiếm phải rộng hơn độ lệch thử. Với nhạc lặp hoặc không đủ tín hiệu, dùng mốc độc lập hoặc BLOCKED, không tự coi lag 0 là đạt. So sánh với dung sai đã duyệt. Kiểm crop và chữ ở kích thước đích, quanh hai phía điểm cắt, chuyển động cực trị, khoảng nghỉ và cuối phim. Tách cảnh tĩnh chủ ý khỏi lỗi đứng hình. Xem và nghe phạm vi đã chốt trong brief trên chính bản cuối. Bắt buộc mà thiếu phép đo hoặc chưa xem đủ là NOT_TESTED + BLOCKED. Ghi vai trò, hash, mốc, quan sát gắn với ý bắt buộc và quyết định. Từ chối nhận xét mẫu “x”. Không tự suy ra người duyệt đã xem từ việc điền đủ trường.

## D8 · Handover và bảo toàn V0.1

_Áp dụng R10, R12_

**Handover manifest** mỗi job liệt kê đường dẫn master từng biến thể kèm SHA-256, revision ID và fingerprint, brief.json, storyboard, timeline.json, mọi stem, phụ đề nếu có, QA kỹ thuật, QA nghệ thuật, capability-log.json, asset-manifest.json, và hướng dẫn dựng lại tối thiểu (inputs đã pin, lệnh khôi phục, phụ thuộc còn thiếu) (R10.1, R12.1).

Hash byte-exact ghi để truy vết. Kết quả khác byte giữa môi trường được chấp nhận nếu đạt tiêu chí brief và duyệt lại (R12.4).

V0.2 job lưu trong cây thư mục không giao nhau với V0.1. Tham chiếu V0.1 output là read-only. Trước nghiệm thu, build sạch và chạy regression V0.1 trong vùng riêng, gồm [hai lượt render cùng HTML](../../../test/repeat.mjs) so thời lượng, độ phân giải và FPS theo R8.5 của V0.1 và kiểm diff baseline (R10.2–R10.4).

**Công bố.** Đóng gói vào thư mục tạm, kiểm manifest, nguồn được phép, ghi công, giới hạn, phiên bản skill và cách lấy lại tài nguyên không được phân phối. So digest master và báo cáo với bản duyệt, rồi chuyển gói hoàn chỉnh sang đường dẫn mới. Không thành công thì giữ log, không đánh dấu delivered.

**Tái sử dụng có chọn lọc.** [Survey](../../../SURVEY_CHECKLIST.md) 01 cho tạo ảnh, 02 chữ động, 03 mixer, 04 giải khớp, 05 Canvas, 06 nhịp và score, 07 tham khảo. [Pipeline cũ](../../../src/pipeline.ts) gợi ý chống stale. [Phim cáo](../../../integrated/lantern/finish.py) cho cách giải mã, [01](../../../studies/01/check.py) cho đối chứng, [02](../../../studies/02/cut.py) cho montage và [03](../../../studies/03/qa.py) cho kiểm layout. Chỉ dùng phần phù hợp đã kiểm quyền và khóa phụ thuộc. Không ghép nguyên repo, copy nhân vật, dùng ngưỡng thử làm mặc định hoặc phụ thuộc runs của tác giả.

## D9 · Kiểm thử âm tính và tính tổng quát

_Áp dụng R11, R12_

**Kiểm thử âm tính** bắt buộc bao phủ stem câm, frame đen, crop mất chi tiết bắt buộc, sai hash asset, thiếu timeline hoặc cue, subtitle cũ, lệch stem ±2 frame và ±150 ms, lỗi encoder, thiếu bằng chứng duyệt. Mỗi trường hợp phải sinh lỗi rõ tên phép kiểm và hành động khắc phục — không xuất bản bản lỗi dù tệp đã tồn tại (R11.1, R11.2).

Phải có đối chứng để phân biệt im lặng, màn đen và cảnh tĩnh chủ ý khỏi lỗi (R11.3). Khi cùng input tạo master khác byte, ghi nhận và kiểm lại bản mới. Nếu tệp đã duyệt bị thay thế thì chặn giao (R11.4).

**E2E từ prompt mới:** Sau khi đóng băng workflow, phải kiểm đầu cuối từ ít nhất hai prompt mới có nhu cầu khác nhau. Không tái dùng nguyên mẫu, kịch bản, bố cục nhận dạng, timeline, asset chủ đạo hay master PoC. Phải có đối chiếu nguồn chứng minh tính mới của từng prompt (R12.3). Bài kiểm này chạy sau khi freeze, không phải trong quá trình xây dựng spec.
