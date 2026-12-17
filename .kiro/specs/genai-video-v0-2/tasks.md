# Tasks · genai-video V0.2

Theo dõi triển khai. Ô trống là chưa nghiệm thu. Mỗi dòng truy vết đến [tiêu chí](requirements.md) và [thiết kế](design.md). Chỉ đánh dấu hoàn thành khi lưu đủ bằng chứng của đúng phiên bản. Các thông số thử chỉ áp dụng cho ca tương ứng.

## M1 · Hợp đồng và skill

[Bằng chứng M1](../../../v2/M1.txt)

- [x] **T01 · Định nghĩa hợp đồng tệp di động**

  _Phụ thuộc — · D2 · R1.1, R1.2, R2.5, R3.1, R4.1, R4.5, R5.1, R5.2, R5.3, R8.1_

  Viết hợp đồng cho brief.json, timeline.json, asset-manifest.json và capability-log.json. Ghi phiên bản, job, revision, biến thể khi áp dụng, giá trị mặc định và quy tắc kiểm liên kết. Đọc lại từ một phiên mới.

  **Nghiệm thu** — Lưu ví dụ UTF-8 hợp lệ và bộ lỗi thiếu trường, phiên bản lạ, dữ liệu mâu thuẫn, đường dẫn thoát job kể cả qua liên kết. Từng lỗi bị từ chối đúng trường.

- [x] **T02 · Tính toán thời gian không tích lũy sai số**

  _Phụ thuộc T01 · D5 · R4.1, R4.2, R4.3_

  Tính biên tuyệt đối bằng số hữu tỉ theo D5. Kiểm cả điểm đúng nửa đơn vị. Phân biệt khoảng nghỉ và chồng lớp khai báo với lỗi.

  **Nghiệm thu** — Bảng 100 đoạn × 0,1 s ở 24000/1001 fps kết thúc ở frame 240. Cộng độ dài đã làm tròn riêng chỉ cho 200. Tăng cue 300 ms ở 48 kHz thêm 14.400 sample. Từ chối biên âm, đoạn rỗng, ID trùng, hụt và chồng ngoài khai báo.

- [x] **T03 · Tập Skill nền tảng**

  _Phụ thuộc T01 · D1, D3 · R1.2, R1.3, R1.4, R1.5, R2.1, R2.2, R2.3, R2.4, R7.1, R7.2, R7.3, R7.4, R7.5_

  Soạn skill có phiên bản cho phát hiện năng lực, brief, storyboard, shot, audio, revision, QA và bàn giao. Mỗi skill có đủ tám mục R1.2 và phương án thay thế. Đối chiếu nguồn tái sử dụng D8 trước khi viết mới.

  **Nghiệm thu** — Đọc và thực hiện tuần tự được ngoài IDE. Thử yêu cầu bắt buộc từng hướng R7.1 với bằng chứng thay thế R7.3. Cả bốn vẫn NOT_TESTED và job bị BLOCKED nếu không đổi brief. Job thường bỏ qua các thử nghiệm này.

## M2 · Job một shot từ brief đến bàn giao

[Bằng chứng M2](../../../v2/jobs/dawn/revisions/r1/variants/main/manifest.json)

- [x] **T04 · Phát hiện năng lực và nhật ký**

  _Phụ thuộc T03 · D3 · R1.3, R1.4, R2.1, R2.2, R2.3, R2.4, R2.5_

  Với brief nháp, đối chiếu các đường khả thi theo R2.1. Kiểm quyền và chi phí trước cả phép thử. Tạo mẫu thật cho năng lực cần dùng, ưu tiên native có sẵn. Đổi môi trường rồi thử lại. Mô phỏng quota UNKNOWN, hết quota, công cụ lỗi và thiếu đường tương đương.

  **Nghiệm thu** — capability-log.json ghi lựa chọn, lý do, lượt gọi, thời gian, phần cứng, giới hạn quan sát và mẫu cho từng năng lực được dùng. UNKNOWN không tự chặn. Khi hết quota chỉ chuyển sang đường được phép đáp ứng đủ brief hoặc BLOCKED. Không lưu bí mật.

- [x] **T05 · Brief, storyboard và duyệt animatic**

  _Phụ thuộc T04 · D2, D4 · R3.1, R3.2, R3.3, R4.4, R5.1, R5.2, R5.3_

  Lập brief một shot không tiếng, không chữ. Ghi profile, dung sai, quyền, storyboard và duyệt animatic. Thử brief mâu thuẫn, kích thước không dương, FPS sai, thời lượng không khả thi và tổ hợp encoder không hỗ trợ.

  **Nghiệm thu** — Lưu brief, manifest, storyboard, mốc xem và phê duyệt. Lỗi chỉ rõ trường và dừng trước render. Từ chối animatic phải ngăn dựng bản đầy đủ.

- [x] **T06 · Dựng shot, fingerprint và render**

  _Phụ thuộc T02, T05 · D4, D5, D6 · R3.4, R4.1, R4.2, R4.5, R8.1, R8.2, R8.6_

  Chốt timeline, dựng shot và ghi shot.json. Ghim đầu vào theo D6, render master theo profile, đối chiếu fingerprint trước và sau. Thử thay một byte trong lúc dựng.

  **Nghiệm thu** — Nguồn, media, thông số, biên shot và nhật ký revision tái kiểm được. Bản hợp lệ vào REVIEW. Bản bị thay đầu vào không được duyệt hoặc ghi đè bản trước.

- [x] **T07 · QA kỹ thuật và QA nghệ thuật**

  _Phụ thuộc T06 · D7 · R9.1, R9.2, R9.3, R9.4, R9.5, R9.6_

  Giải mã toàn bộ master. Đo các mục D7 và xem độc lập từng shot. Ghi mốc, vai trò, nguồn, phạm vi, revision, fingerprint và SHA-256 master trong cả hai báo cáo.

  **Nghiệm thu** — technical.json có kỳ vọng, số đo, đơn vị và dung sai. artistic.md có nhận xét cụ thể. Thử kỹ thuật đạt nhưng sai ý đồ, nhận xét rỗng, thiếu phép đo và duyệt sai hash. Tất cả chặn giao. Kiểm bắt buộc chưa thực hiện là NOT_TESTED + BLOCKED. N/A cần lý do.

- [x] **T08 · Bàn giao job đầu tiên**

  _Phụ thuộc T07 · D8 · R9.5, R10.1, R10.2, R10.3, R12.1, R12.4_

  Đóng gói theo D8, chỉ nhận VERIFIED + PASS cho mọi mục bắt buộc và hai quyết định duyệt hợp lệ. Tái mở từ vùng sạch không có thư mục tạm, kiểm nguồn và cách lấy lại tài nguyên hạn chế.

  **Nghiệm thu** — Đối chiếu từng đường dẫn và digest, thử thiếu tệp hoặc biến thể chưa duyệt. Chỉ gói đầy đủ được chuyển sang đích mới. Giữ nguyên bản đã giao và vùng V0.1.

## M3 · Tiếng Việt, revision và kiểm thử âm tính

[Bằng chứng M3](../../../v2/M3.txt)

- [x] **T09 · Tiếng Việt: giọng, âm thanh và phụ đề**

  _Phụ thuộc T08 · D4, D7 · R6.1, R6.2, R6.3, R6.4, R6.5, R6.6_

  Dựng lượt lời tiếng Việt có người nói trong hình và lời dẫn ngoài hình. Nghe so kịch bản UTF-8, dấu, nhịp, cảm xúc trước mix. Duyệt animatic có tiếng nháp. Tách take, BGM, SFX, ghi gain và giảm nhạc khi che lời. Kiểm phụ đề rời và gắn hình.

  **Nghiệm thu** — Lưu stem, cue, báo cáo nghe master, loudness, true peak, sync, chữ và vùng an toàn. Đối chiếu miệng khi nghỉ với stem riêng theo ngưỡng brief, loại lời dẫn ngoài hình. Stem câm bắt buộc bị từ chối. Thử thêm bản chỉ nhạc và bản phụ đề không giọng, không gọi TTS.

- [x] **T10 · Vòng revision và kiểm soát vô hiệu hóa**

  _Phụ thuộc T09 · D6 · R8.1, R8.2, R8.3, R8.4, R8.5, R8.6_

  Từ bản T09 đã duyệt, thay tài nguyên hình, thay riêng BGM không chi phối hình và thử hết ngân sách sửa trong ba nhánh độc lập.

  **Nghiệm thu** — Nhật ký ghi nguyên nhân, chi phí lượt, kết quả và duyệt từng revision. Giữ lịch sử nhưng vô hiệu duyệt cũ cho bản mới. Nhánh BGM giữ fingerprint hình và tái dùng hình, kiểm lại mix cùng hai lớp QA trên master mới. Hết lượt còn lỗi phải dừng.

- [x] **T11 · Kiểm thử âm tính đầy đủ**

  _Phụ thuộc T10 · D9 · R11.1, R11.2, R11.3, R11.4_

  Tiêm riêng stem câm, frame đen, crop mất chi tiết, sai hash, thiếu timeline, thiếu cue, phụ đề cũ, lỗi encoder, thiếu bằng chứng và bốn độ lệch +2/−2 frame, +150/−150 ms. Dùng fixture 25 fps, dung sai 20 ms. Thử master khác byte cùng đầu vào và tráo tệp sau duyệt.

  **Nghiệm thu** — 13 ca lỗi đều ghi phép kiểm, đầu vào, cách sửa và chặn giao dù có tệp. Ba đối chứng im lặng, đen và tĩnh có chủ ý đạt. Bản khác byte phải duyệt lại. Bản bị tráo mất hiệu lực giao.

## M4 · Quyền và hồi quy V0.1

[Bằng chứng M4](../../../v2/M4.txt)

- [x] **T12 · Quyền tài sản và chặn phân phối**

  _Phụ thuộc T08 · D2, D4 · R5.1, R5.2, R5.3, R2.2_

  Thử tài nguyên có phép, quyền chưa rõ và sinh trong phiên, bao gồm font và giọng. Mô phỏng đường duy nhất cần API tính phí hoặc chuyển dữ liệu ngoài phạm vi.

  **Nghiệm thu** — Manifest ghi nguồn, hash, ghi công và phạm vi. Chặn ngay trước sử dụng ngoài quyền, kể cả khi có xác nhận thiếu chứng cứ. Không mặc định quyền thương mại. Nhật ký cho thấy không gọi dịch vụ ngoài và có lựa chọn hợp lệ hoặc BLOCKED.

- [x] **T13 · V0.1 cô lập và regression đầy đủ**

  _Phụ thuộc T08 · D1, D8 · R3.4, R10.2, R10.3, R10.4_

  Dùng bản sạch riêng của baseline 77913bc. Chạy `npm ci`, `npm test`, `npm run test:render` theo [package.json](../../../package.json). Giữ mọi gate cũ khi chọn V0.1. So danh sách và hash tệp baseline trước và sau.

  **Nghiệm thu** — Lưu log build, test, mã thoát và kết quả [repeat](../../../test/repeat.mjs). Hai lượt cùng HTML phải khớp thời lượng, kích thước và FPS theo R8.5 của V0.1. Phép thay BGM ở T10 độc lập. Diff baseline rỗng.

## M5 · Nhiều engine và biến thể

[Bằng chứng M5](../../../v2/M5.json)

- [x] **T14 · Job đa shot và đa engine**

  _Phụ thuộc T10, T12 · D3, D4, D5 · R3.1, R3.2, R3.3, R3.4, R4.1, R4.2, R4.3, R4.5, R1.5_

  Dựng tuần tự ba shot bằng hai engine, có montage chồng lớp và hai biến thể khác tỉ lệ, FPS, chất lượng và thời lượng. Tăng một lượt lời 300 ms. Nếu có subagent, thử phân vùng ghi theo shot với một đầu mối hợp nhất. Nếu thiếu, ghi NOT_TESTED riêng cho nhánh này.

  **Nghiệm thu** — Lưu shot.json, timeline trước/sau, kiểm màu, alpha, continuity, biên và hai master qua D7. Đối chiếu danh sách phụ thuộc dự kiến với thực tế cho diễn xuất, cue, mix, phụ đề và shot. Phần độc lập giữ nguyên.

## M6 · Nghiệm thu bằng prompt mới

[Bằng chứng M6](../../../v2/ACCEPTANCE.md)

- [x] **T15 · Chốt workflow và chuẩn bị E2E**

  _Phụ thuộc T11, T13, T14 · D9 · R12.1, R12.2, R12.3_

  Ghim commit, skill, schema, công cụ, tiêu chí và thời điểm đóng băng. Sau đó nhờ vai trò độc lập chọn hai prompt chưa từng dùng. Lưu nguyên văn, nguồn và thời điểm. Không tiết lộ nội dung trong fixture phát triển.

  **Nghiệm thu** — Đối chiếu cả hai với nhau, survey, Integrated PoC và job thử bằng hash và xem xét ý tưởng, kịch bản, bố cục, timeline, tài sản chủ đạo và master. Loại cả mẫu chỉ thay tên. Chỉ dùng lại kỹ thuật và tiện ích chung. Nếu sửa workflow, đóng băng lại và chọn cặp mới.

- [x] **T16 · E2E prompt mới thứ nhất**

  _Phụ thuộc T15 · D4, D7, D8, D9 · R12.3, R12.4, R9.5, R10.1, R6.1, R6.2, R6.3, R4.3, R8.2_

  Chạy prompt A có VO, dialogue tiếng Việt, BGM, SFX và phụ đề. Từ prompt lập brief, chọn đường, duyệt storyboard và tiếng nháp, dựng timeline, shot, mix, render, kiểm hai lớp, sửa một cue và duyệt lại trước bàn giao.

  **Nghiệm thu** — Gói D8 kèm bằng chứng tính mới, nhật ký từng bước, lượt gọi, nghe và xem thực tế. Duyệt cũ không mở được cổng giao. Bản sửa đạt VERIFIED + PASS cả hai lớp đúng revision và SHA-256.

- [x] **T17 · E2E prompt mới thứ hai và cổng cuối**

  _Phụ thuộc T16 · D4, D7, D8, D9 · R12.3, R12.4, R9.5, R10.1, R10.4, R11.4, R2.5, R6.4_

  Chạy prompt B độc lập từ đầu theo cùng quy trình đã ghim, một shot im lặng không chữ, khác mục tiêu, phong cách và profile A. Kiểm không tự thêm tiếng hoặc phụ đề. Chạy lại T13.

  **Nghiệm thu** — Hai gói D8 có bằng chứng riêng, không phụ thuộc phiên sản xuất. Kiểm mọi hash, quyền, đủ biến thể và cả hai lớp VERIFIED + PASS trên từng master. Báo cáo cuối tách hồi quy khỏi hai E2E và ghi giới hạn. Thiếu bất kỳ điều kiện bắt buộc nào thì chưa nghiệm thu.
