# Kiểm tra sản xuất sau đánh giá kiến trúc

Lần [thử lại Chuyến cuối sau R4](last-train/README.md) đã giảm cú nhảy khi ngẩng mặt và làm rõ đường nét. Diễn xuất vẫn FAIL, kiểm nghe nhìn đồng thời BLOCKED. Giữ nguyên kết quả các bản cũ bên dưới.

Mốc 39a068a. Chỉ kiểm thử nội bộ. Giữ công cụ dùng chung, chọn kỹ thuật theo nội dung và tài nguyên. Trước khi làm, chốt từng phép kiểm và lưu kết quả thực tế tại đây.

- [x] Đối chứng trước và sau cho AR-01. Tên engine tùy ý không chứng minh năng lực, kể cả ở từng shot. Xác minh bằng chứng ngay cả khi duyệt lại.
- [x] AR-02. Dấu nhỏ di chuyển ở bốn kích thước, đối chứng đứng hình thật, cảnh giữ có chủ đích, bitrate theo brief.
- [x] AR-03, AR-04. Chọn phương pháp đủ đáp ứng, bỏ thao tác không liên quan, kiểm sáng tạo, lời riêng, im lặng, nguồn thật và phương án không hợp lệ.
- [x] AR-05. Tiếp nhận nguồn dựng từ công cụ ngoài, kiểm stereo, ngôn ngữ, phụ đề và profile được hỗ trợ. Không tự đổi yêu cầu.
- [x] Tutorial. Thao tác thật, có thể theo dõi được trạng thái và kết quả.
- [x] Storytelling. Hình minh họa và lời Việt dễ nghe, xem xét riêng đồng bộ và nhịp kể.
- [x] Motion graphics và nội dung dọc. Đọc được chữ, chuyển động rõ ý, có thử nhịp ngắn dạng meme.
- [x] Sản phẩm. Giữ nguồn chính xác, kiểm danh tính và chi tiết trên video. Không đăng lại tài nguyên.
- [x] Anime. Tìm phương pháp phù hợp máy, so chuyển động, thiết kế và diễn xuất với chuẩn đã chọn. Giữ nguyên lịch sử Hồi âm.
- [x] Cinematic và âm thanh không gian. So nguồn thật, dựng theo hành động, kiểm nhịp, chuyển động, chiều sâu và nghe riêng hai kênh. Phân biệt ASMR với nhạc nền.
- [x] Hồi quy sạch V0.1, V0.2, source grounding, gate, bằng chứng và tài liệu vận hành. Lưu gói nội bộ có hash riêng. Không công bố phim.

Kiểm từng đầu ra từ brief, tài nguyên, nháp, duyệt, render, QA, review và gate. Chỉ đóng gói sản phẩm khi đủ bằng chứng. Giữ riêng lỗi và kết quả chưa kiểm chứng. Số hình, FPS và mã thoát không quyết định chất lượng nghệ thuật.

## Kết quả 18/12/2026

**Đã bàn giao nội bộ 6 phim.** Một phim anime thử nghiệm có bản dựng kỹ thuật, chưa đạt yêu cầu để giao. Đây là kiểm nghiệm bằng brief mới do agent soạn cho từng nhóm nội dung. Chưa đánh giá khả năng vận hành không cần người hoặc agent duyệt. Dấu chọn ở trên ghi nhận đã chạy phép kiểm, kết quả nghiệm thu ở bảng dưới.

- Mở `runs/production-check/index.html` trên máy sản xuất. Trang tĩnh chỉ mở các gói hoàn tất, có player, phụ đề, nguồn và hồ sơ duyệt. Đã kiểm phát từng mục bằng Chromium từ file local, kiểm cue tiếng Việt, liên kết tệp và chiều ngang màn hình 390 px. Không cần server.
- Gói nằm dưới `runs/production-check/studio/jobs/<tên>/revisions/<r>/variants/main/`. Mỗi gói có master.mp4, nguồn đã dùng, công cụ đã ghim, storyboard, settings, các bản duyệt, số đo và manifest. Đối với hình nhập từ bên ngoài studio, điểm tái dựng là picture.mp4 đã ghim và PCM gốc của bản phối. Các script sáng tác, thư viện, tài sản dùng chung ngoài gói và lịch sử thử còn trong thư mục đợt kiểm. Không giả định có thể tái sinh chính xác ảnh hoặc giọng từ prompt.
- Thư mục công việc `runs/production-check/<tên>` và log `qa/<tên>-<bước>.log` lưu cục bộ. Git chỉ giữ thay đổi vận hành, kiểm thử và kết quả rút gọn. Không đẩy phim, nguồn tải về hoặc prompt của job. Quyền phân phối công khai chưa đánh giá.

| Tên / revision | Đầu ra kiểm trực tiếp | Dữ liệu đối chiếu và quyết định |
|---|---|---|
| keys / r1 | Tutorial 9 s, 1280×720, 25 fps, câm | PASS. Ghi Chromium mở tệp, Space phát, dừng ở 2245 ms và phát tiếp. So 225 khung với vùng quay, tương quan thấp nhất 0,997171. Bộ đếm gốc ghi 2,24 khi dừng. |
| tale2 / r1 | Đèn nhà bà, 15 s, 960×540, 24 fps | PASS. Tranh giấy tạo mới, bốn bố cục, chọn lần đọc thứ hai bằng Piper VAIS, 5 cue SRT rời, chỉ giọng, −19,17 LUFS. Lời rõ, ngắt được câu cuối, còn âm sắc tổng hợp. |
| send / r1 | Meme chữ động 6 s, 720×1280, 30 fps | PASS. Pin 1%, tiến trình kẹt 99%, tin nhắn sau khi báo gửi. Tự soạn đồ họa, tiếng đếm và chuông, −15,84 LUFS. Bản dọc còn cần kiểm vùng che nếu áp vào một ứng dụng cụ thể. |
| pico3 / r3 | Giới thiệu bo thật 9 s, 1280×720, 30 fps, câm | PASS. Hai lần loại nháp vì số nhỏ và trích dẫn thiếu ngữ cảnh. 270 khung ảnh, 180 lần so vùng chữ. Tách mức xung tối đa khỏi dung lượng flash. |
| sea / r1 | Sóng vỗ, 12 s, 1280×720, 24 fps | PASS. Sóng thật 9–21 s, không BGM, đồ họa theo biên độ từng kênh. Kiểm 60 cửa sổ 200 ms mỗi kênh với nguồn, thấp nhất trái 0,94468 và phải 0,933313. −22,01 LUFS. |
| sky2 / r2 | Dải sáng, 12 s, 1920×1080, 30 fps | PASS. Nháp đầu mất điểm nhấn đèn thành phố, thay đoạn kết. So cả 360 frame với video gốc, tương quan thấp nhất 0,998839. Nhạc và không khí stereo tự soạn, −16,77 LUFS. |
| reel4 / r4 | Chuyến cuối, 8 s, 960×540, 24 fps | Kỹ thuật PASS, diễn xuất FAIL, kiểm nghe nhìn đồng thời BLOCKED. Không bàn giao. Bản xem lỗi `runs/production-check/reel4/master.mp4`. |

### Thực nghiệm và giới hạn

Đã phát các MP4 tại 1× trên Chromium 145, ghi callback khi phát, đối chiếu mốc hình từ chính master, nghe trọn tiếng riêng, nghe tách L/R cho hai bài cực quang và sóng. Độ lệch đo giữa master và mix là 0 mẫu ở các bài có tiếng. Lần phát ghi trong play/ có rơi 1 khung ở keys và 2 ở pico3. Lượt phát riêng trong qa/idle vẫn rơi 1 khung mỗi video. Trình giải mã kiểm đủ khung của cả hai. Không xem số khung rơi là bằng chứng về diễn xuất. Không có phiên duyệt độc lập nghe và thấy liên tục cùng lúc. Sáu bài đã duyệt có phạm vi kiểm theo mốc và nghe riêng. Anime giữ tiêu chuẩn cao hơn theo đề bài.

- **Cinematic thực cảnh.** Trên máy này, chọn cảnh có chuyển động và độ sâu thật rồi cắt theo thay đổi độ sáng và hòa âm cho kết quả thuyết phục nhất trong các bản đã thử. Dùng [phim cực quang ISS của NASA](https://svs.gsfc.nasa.gov/31375/), clip ISS_20251112_071350-20251112_073549_1080p30, đoạn 180–275, 679–789 và 2010–2162 tính cả hai đầu, giữ timestamp. Không suy ra khả năng sinh cảnh phim tùy ý, diễn viên thật hay mô phỏng vật lý từ text.
- **Nguồn sản phẩm.** [Bo](https://commons.wikimedia.org/wiki/File:Top_view_of_a_Raspberry_Pi_Pico_2_microcontroller_board.jpg) và [chip](https://commons.wikimedia.org/wiki/File:Macro_photograph_of_the_RP2350_microcontroller_on_a_Raspberry_Pi_Pico_2_board.jpg) của Profpcde, CC0. Kiểm [trang sản phẩm](https://www.raspberrypi.com/products/raspberry-pi-pico-2/) và [product brief](https://datasheets.raspberrypi.com/pico/pico-2-product-brief.pdf). Gói ghim PDF và trích đoạn nguyên văn. Phép máy so chữ mẫu, người soạn còn phải kiểm ý nghĩa và các tiêu đề lớn.
- **Ghi âm.** [Luftrum, Oceanwavescrushing.ogg](https://commons.wikimedia.org/wiki/File:Oceanwavescrushing.ogg), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Trích đoạn, thay đổi mức, vuốt hai đầu, quy đổi 48 kHz, mã hóa AAC. Không dùng nhạc tổng hợp thay bản thu.
- **Anime nguyên bản.** So với [CM của Kyoto Animation](https://www.kyotoanimation.co.jp/company/cm/imagination/) ở 20,5–26,5 s theo [chuẩn quan sát](anime-study/PLAN.md). Không dùng hình hay tiếng của tham chiếu để sáng tác. R1 bốn góc còn nhảy đuôi tàu. R2 thêm cú dừng trong nước và gương mặt cuối, ánh sáng vẫn bật lại sau tàu đi. R3 cắt khi cửa sổ khuất, bàn tay vào hình theo nấc. R4 thay cách đưa tay lên kính. Cả bốn lần gate đều chặn. Đã thử deliver cho R4 và xác nhận chỉ còn thư mục pending trống, không có gói phát hành.

#### Đối chiếu lại Chuyến cuối

**Rút nhận định R4 là bản tốt nhất.** R4 là lần dựng cuối. Thay đổi một cử chỉ chưa đủ để kết luận chất lượng hình và chuyển động toàn phim tăng. Giữ phiếu duyệt gốc để truy vết. Đánh giá lại dựa trên master giải mã và tệp phân bổ hình, chưa có duyệt nghe nhìn liên tục đồng thời.

- **Hình ảnh.** So `reel3/exposures.txt` với `reel4/exposures.txt` trong thư mục đợt kiểm. Có 154/192 vị trí dùng cùng hình nguồn. Chỉ f80–117 đổi từ reply sang glass, khoảng 1,58 giây. Ở f99 và f110, bàn tay mở sớm hơn và có viền sáng rõ hơn. Hai bản đều phóng tranh 544×306 lên 960×540. Các khung từ f118 đến hết trùng từng pixel sau giải mã bằng OpenCV. Chưa thấy cải thiện độ nét chung.
- **Chuyển động.** Từ R2 đến R4, cảnh chạy f30–38 giữ lần lượt ba tư thế 1, 7 và 13 của platform, mỗi tư thế ba khung. Vai, đầu và tay cùng nhảy vị trí ở f33 và f36 trong khi lớp mưa vẫn chạy. Cắt sang chân cho thấy điểm tiếp đất nhưng chưa xử lý chuyển trọng tâm trong cú chạy.
- **So với Hồi âm.** Xem lại hai bản A và B của [đợt trước](anime-study/README.md). Ở đoạn quay đầu khoảng 3–4 giây, tóc còn văng rồi hạ sau chuyển động đầu. Cảnh chạy của Chuyến cuối chưa thể hiện được độ trễ tương ứng. Hai phim khác đề bài, chưa có căn cứ xếp R4 cao hơn về hình hoặc chuyển động. Mức nghiệm thu anime giữ nguyên FAIL, kiểm nghe nhìn đồng thời BLOCKED.

#### Điều kiện thực hiện

- **Chi phí.** i7-1165G7, Iris Xe, RAM 16 GB. 7 lượt tạo ảnh có/không có tham chiếu cho anime, 1 cho truyện. Quota UNKNOWN. Không gọi API AI trả phí. [RIFE ncnn Vulkan](https://github.com/nihui/rife-ncnn-vulkan) v4.6 chạy GPU 0, khoảng 3,0–4,5 s cho từng dải 9 tư thế 544×306 đã thử. [Mã thử AnimeInterp](https://github.com/lisiyao21/AnimeInterp/blob/main/test_anime_sequence_one_by_one.py) dùng CUDA, chưa kiểm trên máy này. Không có bằng chứng truy cập công cụ sinh video native. Chi phí dựng khác xa giữa các job. Bước render ASMR mất 70,7 s khi máy có tải, ghép hình cực quang đã xuất mất 2,86 s, gate của phim này 76 s và deliver 119 s do kiểm lại. Đây là số đo từng bước, không bao gồm toàn bộ thời gian sáng tác.
- **Phạm vi tái dùng.** Quyết định phương pháp nằm ở [hướng dẫn sản xuất](README.md#method) và 8 skill. RIFE, dựng tay và lớp mưa chỉ là thử nghiệm của một phim. Các mức cấu hình, tốc độ và kết quả trên không áp đặt lên video mới. Hồ sơ Hồi âm trước đây vẫn CLOSED, production FAIL, audiovisual QA BLOCKED.

### Kiểm tra phần dùng chung

| Mục | Trước và sau |
|---|---|
| AR-01 | Tên engine tự khai có thể thành bằng chứng giả. Nay ghi riêng công cụ studio đo được và mẫu do người vận hành khai. Thiếu hash mẫu, ID shot hay duyệt riêng sẽ chặn. Vẫn phải đối chiếu lệnh thực thi, hash không chứng minh được tác giả. |
| AR-02 | Dấu nhỏ từng bị chặn ở 160, 640, 1280 px. Đã kiểm lại 4 kích thước kể cả 320 px. Bổ sung đo thay đổi cục bộ, giữ đối chứng đứng hình, khoảng giữ và sàn bitrate theo brief. Nhiễu hoặc nền chuyển động có thể che lỗi ở chủ thể, vẫn cần xem hình. |
| AR-03/04 | Xếp công việc đủ điều kiện theo bước phát sinh, ưu tiên native khi tương đương. Có đối chứng cần và không cần kỹ thuật thêm. Agent khai lựa chọn và lý do. Không có bộ phân loại prompt tự động. |
| AR-05 | Video đã dựng không cần scene.py. Kiểm PTS, hình học và hash luồng qua ghép. Thử thay video sau nháp, đổi ngôn ngữ, sai thời lượng, sai sample rate, SRT cũ và đảo stereo. Cửa sổ nhiễu trắng đầu tiên của kênh trái đạt 0,834 ở AAC 320 kb/s và 0,961 ở 384 kb/s. Dùng 384 kb/s cho stereo, giữ ngưỡng đối chiếu. |

Hồi quy từ gốc repo bằng Python 3.11 với `-B`. Mốc đỏ ban đầu lưu ở `runs/production-check/before.txt` với 4 failure và 5 error có tính subtest. Bộ cuối bổ sung thêm đối chứng. Các log nằm trong `runs/production-check/qa/`.

- `v2/test_production.py` 10/10, `v2/test_gate.py` 8/8, `v2/test_grounding.py` 9/9, `v2/test_contracts.py` 3/3 và `v2/test_rights.py` 2/2. Chạy lại sau thay đổi công cụ. Một lần chạy giữa lúc thay công cụ bị chặn đúng vì tool drift.
- `v2/test_variants.py`, `v2/negative.py` và `v2/acceptance_check.py` thành công. `v2/test_media_sources.py runs/v021/media-qa` chặn sai video, ngày nguồn, ngày trên master, dịch ảnh và thay bản thu bằng TTS.
- `v2/regress.py ../runs/production-check/qa/v01.log` xuất sạch V0.1 ở 77913bc, 18/18 và hai render 24 s 1080p30, tệp baseline không thay đổi. Không sửa SPEC.
- Đã đo lại khi review, gate và đóng gói. Kiểm thêm SHA-256 độc lập khớp 232 mục của 6 manifest, bản làm việc, master đã phát, technical và approval. Xem `qa/recheck.json`, `qa/player.json` và `play/<tên>-play/log.json`. Kiểm kê không thay thế gate.

### SHA-256 của MP4

```text
f3d0d3344338d11357813c3f42d8ec82e6b4351a48f8d551a976f605bff67ae5  keys/master.mp4
d14b25a5fb01cfd6ab2c7f3bcc84529a3701373c2eed09c88f92e219a93f4219  tale2/master.mp4
17166a442776f66f035238eb0f7ab8359b1481f8a81232407c41887b00373dc1  send/master.mp4
a6c95d499d4113361d2c6fc8fc879a74f252e0dc72191938c8780aa5e6eb9992  pico3/master.mp4
39912af783d34c9b5cf8e6f01ae8fb9141fa515035b86242aa1a2b1a22bf7a76  sea/master.mp4
8644734eac1e68199ae52a60d059b6b93ba340741727eb051f446c0b270027cf  sky2/master.mp4
29a86aa2d72f75934a56b1388248f2310c07964a21c767b71328c5b7004968f8  reel4/master.mp4
```
