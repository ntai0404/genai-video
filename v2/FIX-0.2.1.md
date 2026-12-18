# V0.2.1 · Source Grounding & QA Integrity

**18/12/2026 · VERIFIED PASS cho V0.2.1 và bản thử R2 nội bộ.** Đối chiếu b75f61e. Giữ nguyên baseline V0.1 và các gói lịch sử V0.2. R1 vẫn bị chặn. Phát hành mã nguồn và kết quả đo, giữ video thử nghiệm cùng tài nguyên tại máy. Phê duyệt QA không cấp quyền công bố.

## Checklist sửa lỗi

- [x] RC-01. [Quy trình](../AGENTS.md) và [8 skill](skills/) yêu cầu chốt từng lần dùng trước sáng tạo. Agent tự tìm và đối chiếu nguồn. [grounding.acquire](grounding.py) nhận đường dẫn hoặc HTTPS trực tiếp, kiểm định dạng, giải mã, hash và dừng khi lỗi. Không có fallback sinh ảnh hay tiếng.
- [x] RC-02. [contracts.permitted](contracts.py) kiểm kênh nhận, xuất xứ, danh tính và phiên bản. [studio.assets](studio.py) ghi giấy phép thiếu là UNKNOWN. Thông tin quyền được lưu khi có. Render, duyệt và đóng gói nội bộ không cần giấy phép, xác nhận đóng gói hay duyệt phân phối. [sound.mix](sound.py) không gán mọi take cho Piper.
- [x] RC-03. Shot khai tài nguyên sử dụng, mỗi mục có mốc và bản chuẩn. [compare](grounding.py) kiểm đúng vùng trên toàn khoảng đã khai, đúng đoạn footage, chữ và bản ghi trên chính MP4. Kiểm bằng mắt và tai vẫn bắt buộc.
- [x] RC-04. [approve, artistic, judge](studio.py) nhận quyết định tường minh PASS, FAIL hoặc BLOCKED. Phiếu mặc định BLOCKED và NOT_TESTED. Chặn thiếu nhận xét hoặc mẫu trống theo D7. Độ dài và lời khen chê không quyết định PASS.
- [x] RC-05. [gate và deliver](studio.py) đòi đủ VERIFIED PASS, khớp phiên bản, hash đầu vào, bản ghi render, nguồn, master, phiếu và báo cáo. Đo lại toàn bộ master và nguồn, tái tạo bảng hình trong bộ nhớ, kiểm bản sao trước khi giao. Gói schema 1 chỉ kiểm kê trong mã mới.
- [x] Hồi quy V0.1, V0.2 và kiểm thử với agent mới. Xem bằng chứng bên dưới.
- [x] R2 dùng hai JPEG bản in thật, giữ hướng và khung, có lời dẫn, BGM, SFX và phụ đề. [Bằng chứng](evidence-0.2.1/r2.json) gắn trực tiếp với hash master và phê duyệt nội bộ.

## Chín nhóm nghiệm thu RCA

Đạt nghĩa là cổng ra quyết định đúng với đối chứng. Bản lỗi phải bị từ chối. Đây là chín nhóm tình huống, số lượng phương thức unit test được ghi riêng trong [kết quả](evidence-0.2.1/tests.json).

| # | Phép thử | Kết quả VERIFIED |
|---|---|---|
| 1 | R1 nguyên trạng | [Gate BLOCKED và đối chiếu hai ảnh FAIL](evidence-0.2.1/incident.json). Hash R1 và chứng cứ RCA không đổi. |
| 2 | Thiếu nguồn, HTTP 404 mô phỏng, HTML giả ảnh, sai hash, AI thế chỗ | [test_retrieval_and_no_generated_fallback](test_grounding.py) chặn và không xuất tệp nhận sai. |
| 3 | Có nguồn đúng nhưng master bỏ qua hoặc thay | Chặn ảnh vắng, lật toàn bộ và lật đúng một frame. [Thử nghiệm media](evidence-0.2.1/media-negative.txt) còn chặn sai vùng, clip sai 215 frame và bản TTS thay bản ghi. |
| 4 | Sai phiên bản, đối tượng, hướng hoặc dữ kiện | edition, entity, hash, phép lật ảnh, liên kết shot đều có đối chứng. Thay riêng năm 1972 thành 1973 ban đầu lọt trung bình cả vùng. Kiểm độ sáng từng pixel chữ chặn ngay frame 0. Điều kiện ngữ nghĩa cần duyệt riêng. |
| 5 | Từ chối dù nhận xét dài | [Phiếu âm tính](test_grounding.py) chặn FAIL ở nháp và bản cuối, BLOCKED, INFERRED, NOT_TESTED, thiếu mục, phiếu khác hash, bằng chứng bị sửa, sai nguồn và nhận xét mẫu. |
| 6 | Phân biệt nguồn chưa xác minh và giấy phép chưa biết | [test_rights](test_rights.py) chặn thiếu xuất xứ. [test_unknown_rights_internal_only](test_grounding.py) cho qua nội bộ khi thiếu thông tin quyền. Xét phân phối riêng. Kiểm chuỗi dẫn xuất theo hash cha và phép đổi đã khai. |
| 7 | Tư liệu gốc và nền do AI tạo | Bốn nguồn và nền giấy AI qua QA, gate, deliver nội bộ và kiểm kê. Bản ghi được resample và trộn theo cue có quan hệ cha. |
| 8 | Tệp chỉ định qua kênh người dùng | Fixture mô phỏng upload đạt, thử tráo bị chặn. Agent độc lập dùng ảnh NASA cấp qua đề bài kiểm thử. Không coi đây là chứng cứ quyền của mọi tệp upload. |
| 9 | Toàn bộ hư cấu tự sáng tạo | test_original_creative dựng được master không tiếng, có quyết định từng shot và yêu cầu. Không cần nguồn ngoài. |

## Đối chiếu sự cố và R2

R1 vẫn ở workspace riêng. Đã kiểm CRC và so từng byte với bản sao local của 173 tệp R1 và RCA, gồm cả dữ liệu âm tính cố ý làm sai. Không dùng bản thử trong đó để giao. [audit_r1.py](audit_r1.py) đọc master trực tiếp, so slot cũ 370×484 bằng vùng giữa giữ tỉ lệ bản chuẩn 332×484. Ở frame 144 và 264, MAE lần lượt 80,43 và 71,96. Điểm đo chứng minh vùng khác ảnh chuẩn. Nhận định sai artwork và mũi tên dựa trên đối chiếu trực tiếp và bằng chứng RCA. SHA-256 của danh sách hash RCA là `7b81e2253c411b2fbac50cee66ca16be9d8122438333b97e335a08c56fb56644`.

Đã tìm và xem hai ảnh TCGplayer 500×730, đọc được mã ALIN và phần hiệu ứng. Loại hai preview 200×290 đóng SAMPLE và hai bản khác ghi Replica. Dùng [dữ liệu sản phẩm](https://tcgcsv.com/tcgplayer/2/23995/products) để tra ID và đối chiếu với nguồn chính thức.

- [Konami 21165](https://www.db.yugioh-card.com/yugiohdb/card_search.action?cid=21165&ope=2&request_locale=en) và [ALIN-EN028](https://www.tcgplayer.com/product/629407) khớp DARK, Spellcaster, cấp 2, 500/0. Bỏ Sweet để vô hiệu hiệu ứng đối thủ khi họ phản hồi kích hoạt Live☆Twin.
- [Konami 21189](https://www.db.yugioh-card.com/yugiohdb/card_search.action?cid=21189&ope=2&request_locale=en) và [ALIN-EN052](https://www.tcgplayer.com/product/629440) khớp LIGHT, Fiend, Link 1, ATK 100, mũi tên phải trên ảnh. Gửi quái Lil-la từ Deck hoặc Extra Deck xuống mộ. Trong lượt đó rút một lá khi mỗi phản hồi của đối thủ với kích hoạt hiệu ứng quái Ki-sikil hoặc Lil-la được xử lý.

**R2 đã nghiệm thu nội bộ.** Dựng theo prompt lưu trong plan R1. Không xác nhận được câu chữ trước khi agent lập plan. Dùng bản TCG tiếng Anh, không khẳng định đây là đợt phát hành mới hiện nay. Cả hai nguồn ghi license UNKNOWN. Gói mang scope internal và publication NOT_ASSESSED.

- [Kết quả đo và phê duyệt R2](evidence-0.2.1/r2.json) gắn với MP4 H.264 1920×1080, 24 fps, 18 giây. Giải mã đủ 432 frame. Bốn đoạn ảnh tĩnh thuyết minh chuyển bằng cắt thẳng. Đo 512 lượt vùng ảnh lá bài, tương quan thấp nhất 0,99794. Hai lá cùng xuất hiện trong 80 frame đầu. Đối chiếu mã bản in trong 352 frame tiếp theo.
- Xem 25 mốc của MP4, gồm hai phía của ba điểm cắt. Kiểm ảnh lớn tại frame 144 và 345, đối chiếu thông số, điều kiện hiệu ứng, mũi tên Link và chữ trên phim. Không hoạt họa nhân vật. Chữ nhỏ trên thẻ cần xem ở kích thước gốc.
- Nghe trọn 18 giây AAC mono 48 kHz, đối chiếu bốn câu với phụ đề, nhạc cyber-pop và hiệu ứng. Piper phát âm tên riêng theo âm Việt. Đo −21,06 LUFS, −3,58 dBTP. Mix và từng stem lệch 0 mẫu theo phép đo tương quan. Cả 26 mục duyệt nghệ thuật VERIFIED PASS.
- Đường dẫn local tính từ gốc project là `runs/v021/eviltwin-r2/studio-release/jobs/eviltwin-support/revisions/r2/variants/main/`. Giữ nguyên cả job, manifest và bằng chứng kiểm thử trong workspace. So SHA-256 trước khi dùng lại.

## Bốn nguồn độc lập và agent mới

[Ảnh Trái Đất và ngày chụp](https://commons.wikimedia.org/wiki/File:The_Earth_seen_from_Apollo_17.jpg) của phi hành đoàn Apollo 17, [giọng Jessica Nguyen / Pamputt](https://commons.wikimedia.org/wiki/File:LL-Q9199_%28vie%29-Jessica_Nguyen_%28Pamputt%29-anh_h%C3%B9ng_ca.wav) và [Water surface của 17davidsons](https://commons.wikimedia.org/wiki/File:Water_surface.webm) được đối chiếu với [manifest](evidence-0.2.1/asset-manifest.json). Dùng ảnh NASA và ngày tháng riêng lẻ, WAV và WebM CC0, nền từ Moon R2 chỉ để đánh giá nội bộ.

[Đo master](evidence-0.2.1/technical.json) gồm 100 frame, 800×480, 25 fps, 4 giây. Tương quan thấp nhất cho ảnh 0,999559, chữ 0,995807, footage 0,995523 và chín cửa sổ tiếng 0,997507. AAC mono 48 kHz, −24,15 LUFS, −6,33 dBTP, lag 0 mẫu. [Kiểm trực tiếp](evidence-0.2.1/observations.json) tại bảy mốc và nghe toàn bộ tiếng. So thêm ảnh gốc, khung footage ở 2 giây và WAV. [Duyệt](evidence-0.2.1/approval.json) chỉ có giá trị với đúng các hash này.

[Phiên không kế thừa RCA](evidence-0.2.1/independent.json) tự đọc hướng dẫn, dựng phim im lặng 96 frame, thử lật duy nhất frame 37. Preview trùng hash nhưng QA bắt đúng khung. Phiên đầu phát hiện mẫu x có thể qua dù D7 cấm. Đã sửa và bổ sung kiểm thử hồi quy. Phiên độc lập chạy lại từ preview, master đúng giữ nguyên hash, bản lật bị chặn, mẫu x bị từ chối ở cả approve và review. Gate cũng chặn bản có nhận xét mẫu.

[Kiểm lại độc lập trên bản phát hành](evidence-0.2.1/release-check.json) dùng ảnh NASA, bỏ trường license, đi từ preview qua review và gate nội bộ. Manifest ghi UNKNOWN, không đánh dấu được phân phối. Phiên này đã tái hiện một lỗi ở bản trước khi rút gọn observed chỉ còn decode và sources rồi cập nhật hash. Sau sửa, review và gate đo lại và chặn thiếu số đo, chặn thay bảng hình bằng preview dù đã thay hash. Đổi byte nguồn cũng bị gate chặn. Các lần kiểm không sửa master, bảng hình hoặc báo cáo kỹ thuật.

## Tái kiểm

Từ gốc project dùng Python 3.11 với -B, có thể thêm -O. Chạy từng script test_contracts, test_rights, test_gate, test_variants, test_grounding, negative và acceptance_check trong v2. negative dùng đúng công cụ đã ghim từ Moon để thử lỗi lịch sử trong tiến trình riêng. acceptance_check đối chiếu pin Windows với blob đã khôi phục xuống dòng và xác nhận gói lịch sử không được gate mới duyệt lại. [Regression V0.1](evidence-0.2.1/baseline.txt) từ 77913bc đạt 18 test và hai lần render 24 giây 1080p30. Diff ngoài V0.2 chỉ có hai tài liệu bàn giao tại thời điểm chạy.

```powershell
python -B v2/audit_r1.py v2/jobs/eviltwin-support/revisions/r1/variants/main runs/rca-eviltwin-r1 runs/v021/research
python -B v2/media_check.py runs/v021/research runs/v021/new-media
# Xem nghe và chạy các bước của AGENTS.md trong new-media trước khi thử âm tính.
python -B v2/test_media_sources.py runs/v021/new-media
```

Nguồn riêng của audit gồm hai JPEG theo ID sản phẩm, master và bộ chứng cứ gốc. Test bốn nguồn cần earth.jpg, earth.html, voice.wav và water.webm theo các trang trên, đúng pin [media_check.py](media_check.py). Khi thiếu dữ liệu local không được báo PASS. Chỉ lưu báo cáo, mã và hash lên remote. Xem [giới hạn phép đo](README.md#sources) trước khi áp dụng cho dạng dựng khác.
