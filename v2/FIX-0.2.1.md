# V0.2.1 · Source Grounding & QA Integrity

**Ứng viên ngày 18/12/2026 · BLOCKED phát hành.** Mốc đối chiếu b75f61e. Giữ nguyên V0.1, V0.2 và toàn bộ gói lịch sử. Không dùng R1 để giới thiệu thẻ thật. Chưa có quyền đã xác minh cho ảnh R2 và chưa có master R2 để duyệt.

## Checklist sửa lỗi

- [x] RC-01. [Quy trình](../AGENTS.md) và [8 skill](skills/) yêu cầu chốt từng lần dùng trước sáng tạo. Agent tự tìm và đối chiếu nguồn. [grounding.acquire](grounding.py) nhận đường dẫn hoặc HTTPS trực tiếp, kiểm định dạng, giải mã, hash và dừng khi lỗi. Không có fallback sinh ảnh hay tiếng.
- [x] RC-02. [contracts.permitted và grounding](contracts.py) tách kênh nhận, nguồn hình thành, chứng cứ, phạm vi, thời hạn, quyền kèm tệp và chuỗi biến đổi. [studio.assets](studio.py) không suy quyền từ tên hoặc loại tệp. [sound.mix](sound.py) không gán mọi take cho Piper.
- [x] RC-03. Shot khai tài nguyên sử dụng, mỗi mục có mốc và bản chuẩn. [compare](grounding.py) kiểm đúng vùng trên toàn khoảng đã khai, đúng đoạn footage, chữ và bản ghi trên chính MP4. Kiểm bằng mắt và tai vẫn bắt buộc.
- [x] RC-04. [approve, artistic, judge](studio.py) nhận quyết định tường minh PASS, FAIL hoặc BLOCKED. Phiếu mặc định BLOCKED và NOT_TESTED. Chặn thiếu nhận xét hoặc mẫu trống theo D7. Độ dài và lời khen chê không quyết định PASS.
- [x] RC-05. [gate và deliver](studio.py) đòi đủ VERIFIED PASS, khớp phiên bản, hash đầu vào, bản ghi render, nguồn, master, phiếu và báo cáo. Đo lại nguồn, kiểm quyền còn hiệu lực và kiểm cả bản sao trước khi giao. Gói schema 1 chỉ kiểm kê trong mã mới.
- [x] Hồi quy V0.1, V0.2 và kiểm thử với agent mới. Xem bằng chứng bên dưới.
- [ ] R2 cần bản in có quyền sử dụng và kèm nguồn, dựng đủ 18 giây, đối chiếu hình, thông số, điều kiện hiệu ứng, tiếng và phụ đề trên master. Chưa được phép chuyển trạng thái vận hành.

## Chín nhóm nghiệm thu RCA

Đạt nghĩa là cổng ra quyết định đúng với đối chứng. Bản lỗi phải bị từ chối. Đây là chín nhóm tình huống, số lượng phương thức unit test được ghi riêng trong [kết quả](evidence-0.2.1/tests.json).

| # | Phép thử | Kết quả VERIFIED |
|---|---|---|
| 1 | R1 nguyên trạng | [Gate BLOCKED và đối chiếu hai ảnh FAIL](evidence-0.2.1/incident.json). Hash R1 và chứng cứ RCA không đổi. |
| 2 | Thiếu nguồn, HTTP 404 mô phỏng, HTML giả ảnh, sai hash, AI thế chỗ | [test_retrieval_and_no_generated_fallback](test_grounding.py) chặn và không xuất tệp nhận sai. |
| 3 | Có nguồn đúng nhưng master bỏ qua hoặc thay | Chặn ảnh vắng, lật toàn bộ và lật đúng một frame. [Thử nghiệm media](evidence-0.2.1/media-negative.txt) còn chặn sai vùng, clip sai 215 frame và bản TTS thay bản ghi. |
| 4 | Sai phiên bản, đối tượng, hướng hoặc dữ kiện | edition, entity, hash, quyền lật, liên kết shot đều có đối chứng. Thay riêng năm 1972 thành 1973 ban đầu lọt trung bình cả vùng. Kiểm độ sáng từng pixel chữ chặn ngay frame 0. Điều kiện ngữ nghĩa cần duyệt riêng. |
| 5 | Từ chối dù nhận xét dài | [Phiếu âm tính](test_grounding.py) chặn FAIL ở nháp và bản cuối, BLOCKED, INFERRED, NOT_TESTED, thiếu mục, phiếu khác hash, bằng chứng bị sửa, sai nguồn và nhận xét mẫu. |
| 6 | Thiếu xuất xứ, quyền không rõ, hết hạn hoặc không được kèm file | [test_rights](test_rights.py) và test_unknown_rights chặn. Bản dẫn xuất có cha đúng và phép đổi hợp lệ qua kiểm hợp đồng. |
| 7 | Bản gốc được phép trên nền sinh | Bốn nguồn và nền giấy AI qua QA, gate, deliver nội bộ và kiểm kê. Bản ghi được resample và trộn theo cue có quan hệ cha. |
| 8 | Tệp chỉ định qua kênh người dùng | Fixture mô phỏng upload đạt, thử tráo bị chặn. Agent độc lập dùng ảnh NASA cấp qua đề bài kiểm thử. Không coi đây là chứng cứ quyền của mọi tệp upload. |
| 9 | Toàn bộ hư cấu tự sáng tạo | test_original_creative dựng được master không tiếng, có quyết định từng shot và yêu cầu. Không cần nguồn ngoài. |

## Đối chiếu sự cố và R2

R1 vẫn ở workspace riêng. Đã kiểm CRC cả 173 tệp trong bản sao phòng sự cố local, gồm cả dữ liệu âm tính cố ý làm sai. Không dùng bản thử trong đó để giao. [audit_r1.py](audit_r1.py) đọc master trực tiếp, so slot cũ 370×484 bằng vùng giữa giữ tỉ lệ bản chuẩn 332×484. Ở frame 144 và 264, MAE lần lượt 80,43 và 71,96. Điểm đo chứng minh vùng khác ảnh chuẩn. Nhận định sai artwork và mũi tên dựa trên đối chiếu trực tiếp và bằng chứng RCA. SHA-256 của danh sách hash RCA là `7b81e2253c411b2fbac50cee66ca16be9d8122438333b97e335a08c56fb56644`.

Đã tìm và xem hai ảnh TCGplayer 500×730, đọc được mã ALIN và phần hiệu ứng. Loại hai preview 200×290 đóng SAMPLE và hai bản khác ghi Replica. Dùng [dữ liệu sản phẩm](https://tcgcsv.com/tcgplayer/2/23995/products) để tra ID và đối chiếu với nguồn chính thức.

- [Konami 21165](https://www.db.yugioh-card.com/yugiohdb/card_search.action?cid=21165&ope=2&request_locale=en) và [ALIN-EN028](https://www.tcgplayer.com/product/629407) khớp DARK, Spellcaster, cấp 2, 500/0. Bỏ Sweet để vô hiệu hiệu ứng đối thủ khi họ phản hồi kích hoạt Live☆Twin.
- [Konami 21189](https://www.db.yugioh-card.com/yugiohdb/card_search.action?cid=21189&ope=2&request_locale=en) và [ALIN-EN052](https://www.tcgplayer.com/product/629440) khớp LIGHT, Fiend, Link 1, ATK 100, mũi tên phải trên ảnh. Gửi quái Lil-la từ Deck hoặc Extra Deck xuống mộ. Trong lượt đó rút một lá khi mỗi phản hồi của đối thủ với kích hoạt hiệu ứng quái Ki-sikil hoặc Lil-la được xử lý.
- Tạm bám bản TCG tiếng Anh đã dùng trong R1. Không khẳng định mới phát hành hiện nay. [Hướng dẫn của Konami](https://www.konami.com/yugioh/guide/movieguideline) và [điều khoản TCGplayer](https://help.tcgplayer.com/hc/en-us/articles/205004918-Terms-of-Service) chưa xác lập quyền dùng và đóng gói hai ảnh tải từ bên thứ ba cho trường hợp này. Cả hai bản ghi thiếu giấy phép đều bị permitted chặn. Không gỡ watermark, tạo ảnh thay thế hoặc đưa scan vào Git.

**R2 chỉ có bản nháp local.** Lấy prompt đã lưu trong plan R1, giữ 16:9, 18 giây. Không xác nhận được nguyên văn trước khi agent lập plan. Đã sửa lời và phụ đề, thử hai cách đọc bằng Piper, nghe đủ bản mix 18 giây với BGM và SFX cũ. Tên riêng còn mang âm Việt hóa. Thông tin, thời gian, hash cha, nguồn và lý do dừng nằm trong `runs/v021/eviltwin-r2/timed/`. Đây chưa phải nghiệm thu âm thanh hay hình ảnh trên master.

## Bốn nguồn độc lập và agent mới

[Ảnh Trái Đất và ngày chụp](https://commons.wikimedia.org/wiki/File:The_Earth_seen_from_Apollo_17.jpg) của phi hành đoàn Apollo 17, [giọng Jessica Nguyen / Pamputt](https://commons.wikimedia.org/wiki/File:LL-Q9199_%28vie%29-Jessica_Nguyen_%28Pamputt%29-anh_h%C3%B9ng_ca.wav) và [Water surface của 17davidsons](https://commons.wikimedia.org/wiki/File:Water_surface.webm) được đối chiếu với [manifest](evidence-0.2.1/asset-manifest.json). Dùng ảnh NASA và ngày tháng riêng lẻ, WAV và WebM CC0, nền từ Moon R2 chỉ để đánh giá nội bộ.

[Đo master](evidence-0.2.1/technical.json) gồm 100 frame, 800×480, 25 fps, 4 giây. Tương quan thấp nhất cho ảnh 0,999559, chữ 0,995807, footage 0,995523 và chín cửa sổ tiếng 0,997507. AAC mono 48 kHz, −24,15 LUFS, −6,33 dBTP, lag 0 mẫu. [Kiểm trực tiếp](evidence-0.2.1/observations.json) tại bảy mốc và nghe toàn bộ tiếng. So thêm ảnh gốc, khung footage ở 2 giây và WAV. [Duyệt](evidence-0.2.1/approval.json) chỉ có giá trị với đúng các hash này.

[Phiên không kế thừa RCA](evidence-0.2.1/independent.json) tự đọc hướng dẫn, dựng phim im lặng 96 frame, thử lật duy nhất frame 37. Preview trùng hash nhưng QA bắt đúng khung. Phiên đầu phát hiện mẫu x có thể qua dù D7 cấm. Đã sửa và bổ sung kiểm thử hồi quy. Phiên độc lập chạy lại từ preview, master đúng giữ nguyên hash, bản lật bị chặn, mẫu x bị từ chối ở cả approve và review. Gate cũng chặn bản có nhận xét mẫu.

## Tái kiểm

Từ gốc project dùng Python 3.11 với -B, có thể thêm -O. Chạy từng script test_contracts, test_rights, test_gate, test_variants, test_grounding, negative và acceptance_check trong v2. negative dùng đúng công cụ đã ghim từ Moon để thử lỗi lịch sử trong tiến trình riêng. acceptance_check đối chiếu pin Windows với blob đã khôi phục xuống dòng và xác nhận gói lịch sử không được gate mới duyệt lại. [Regression V0.1](evidence-0.2.1/baseline.txt) từ 77913bc đạt 18 test và hai lần render 24 giây 1080p30. Diff ngoài V0.2 chỉ có hai tài liệu bàn giao tại thời điểm chạy.

```powershell
python -B v2/audit_r1.py v2/jobs/eviltwin-support/revisions/r1/variants/main runs/rca-eviltwin-r1 runs/v021/research
python -B v2/media_check.py runs/v021/research runs/v021/new-media
# Xem nghe và chạy các bước của AGENTS.md trong new-media trước khi thử âm tính.
python -B v2/test_media_sources.py runs/v021/new-media
```

Nguồn riêng của audit gồm hai JPEG theo ID sản phẩm, master và bộ chứng cứ gốc. Test bốn nguồn cần earth.jpg, earth.html, voice.wav và water.webm theo các trang trên, đúng pin [media_check.py](media_check.py). Khi thiếu dữ liệu local không được báo PASS. Chỉ lưu báo cáo, mã và hash lên remote. Xem [giới hạn phép đo](README.md#sources) trước khi áp dụng cho dạng dựng khác.
