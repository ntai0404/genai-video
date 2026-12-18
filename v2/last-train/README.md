# Chuyến cuối · thử lại chuyển động và chất lượng nét

Xem [R5 diễn xuất](acting/README.md) để đối chiếu R3 và R5 cùng 60 fps.

Xem [bản thử 60 và 48 fps tiếp theo](hfr/README.md) để so sánh với bản 24 fps dưới đây.

- [x] Chốt đối chứng R4, Hồi âm B và điều kiện bác bỏ trước khi render.
- [x] Thử lấy tư thế từ chuyển động thật, kiểm tra nhịp vai, khuỷu, tay, đầu, chân của đoạn chạy.
- [x] Vẽ lại bằng công cụ native, kiểm tra nhân dạng, hướng và thứ tự động tác.
- [x] Thử xử lý video trên GPU tại máy, so cùng khung với Lanczos. Kiểm tra mất chi tiết và nhấp nháy trên các đoạn đã soi.
- [x] Dựng 8 giây với âm thanh gốc. So A/B ở cùng kích thước và nhịp phát.
- [x] Kiểm tra trực tiếp mặt, vải, tóc, tiếp xúc, cắt nối, âm thanh, bằng chứng và trạng thái bàn giao.

Mục tiêu là thấy rõ một chu kỳ chạy có chuyển trọng lượng, khuỷu đổi bên, tóc và áo theo quán tính, rồi dừng và ngẩng mặt. Giữ nhân vật và nội dung. Bác bỏ sản phẩm nếu động tác vẫn đọc như đổi ảnh, nét mặt đổi người, nét vẽ nát hoặc tương tác thiếu sức nặng. Không tính tăng độ phân giải, số hình hoặc kiểm tra kỹ thuật là bằng chứng chất lượng.

## Kết luận ngày 18/12/2026

**Kỹ thuật PASS · Diễn xuất FAIL · Nghe nhìn liên tục BLOCKED · Không phát hành.** Nghiên cứu riêng sau [R4](../PRODUCTION-CHECK.md), cùng brief, nhân vật, âm thanh và hai tiêu chí nghiệm thu. Checklist trên ghi việc đã kiểm. R4 và case Hồi âm vẫn giữ nguyên. Chưa có cơ sở gọi bản này là bản tốt nhất.

Thư mục máy dựng là `runs/last-train/`. Xem `AB.mp4` ở 1×, R4 trái, thử nghiệm phải, cùng đồng hồ và cùng kích thước hiển thị 960×540 mỗi bên. Xem chi tiết ở `new/master.mp4`. Đối chiếu `qa/detail-master.png` và `qa/lift-master.png`. Mọi số khung bắt đầu từ 0. Phần xác minh lưu tại [record.json](record.json).

| Đoạn | Quan sát trực tiếp trên hai MP4 | Giới hạn của kết luận |
| --- | --- | --- |
| f24–38, 1,00–1,63 s | R4 vào cảnh chạy ở f30, đổi cỡ nhân vật qua ba dáng chính diện. Bản thử vào sớm hơn 6 khung, theo ngang. Thấy khuỷu tay sau lưng, nắm tay đi qua ngực lên cằm rồi hạ, hai vạt áo tung ra. Hướng chạy khớp hướng giày. | Đã thay cả góc máy lẫn thời gian. Không tách được đóng góp riêng của dữ liệu chuyển động. f31→32 và f35→36 thiếu chặng giữa. Mái tóc còn cứng. Không thấy chân trong cảnh chạy nên chưa xác minh bước tiếp đất toàn thân. |
| f39–53, 1,63–2,25 s | Gót đáp, nước bắn ở f42. Có pha hạ chân trước khi dừng. Mép gót sau mềm ở f48. | Không lấy tiếng bước làm bằng chứng khớp mọi điểm chạm. |
| f75, 94, 146 | Ở cùng cỡ hiển thị, mí mắt, khóe miệng, đường tách tóc bớt nhòe. Nước mắt cô gái còn rõ, một phần vân má và giọt mưa nhỏ mất. | Phục hồi có thể đổi nét. Không xác nhận có thêm chi tiết gốc. |
| f168–191, 7,00–8,00 s | R4 cúi đầu rồi đổi thẳng sang mở mắt ở f177. Bản thử nâng cằm khi mắt nhắm rồi mới hé mắt. Biên mặt nhảy ít hơn. | Vệt sáng nền và khẩu hình hé miệng lặp một phần vì dùng lại tư thế. Tóc và cổ áo thiếu chuyển động trễ. |

[compare.py](compare.py) giải mã cả hai master về 960×540, lấy biên trái vùng da lớn nhất trong cửa sổ quanh mũi. Từ f168 đến f191, khoảng cách lớn nhất giữa hai mẫu liên tiếp từ 142,47 px (176→177) xuống 25,30 px (175→176). Đây là dấu hiệu của cú nhảy cục bộ, có thể bị ảnh hưởng bởi phân vùng màu. Dải hình kiểm lại các mốc. Không dùng số này để chấm diễn xuất.

Ở [Hồi âm B](../anime-study/B.md) đoạn quay nhìn ra biển, tóc còn văng sau khi đầu đã đổi hướng. Trong [đoạn chuẩn](../anime-study/PLAN.md) ở khoảng giây 3–4,7, ánh mắt dẫn chuyển động, sau đó vai và tóc mới chuyển rồi hạ. Bản này chưa tái hiện được độ trễ đó. Không sao chép hình hay nhân vật tham chiếu vào đầu vào sinh tranh.

## Thử nghiệm và quyết định

1. **Dáng chạy.** So `127_05` (hãm gấp) với [127_03 Run, BVH](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/127/127_03.bvh) ở 120 Hz. Tái sử dụng phép tính khớp của [frontier](../frontier/pose.py), kiểm hash riêng. [guide.py](guide.py) chiếu chín mẫu 255–319 cách nhau tám mẫu và thu khoảng vai theo tỉ lệ tranh. Dữ liệu hướng dẫn tư thế, không điều khiển trực tiếp nhân vật. Đường đi thực của đầu trong bản vẽ khác mẫu.
2. **Tranh và máy quay.** GPT Image native tạo hai tấm riêng theo [chỉ dẫn](prompts.json) và thiết kế nam R4. [track.py](track.py) tách nền xanh, xử lý viền, đặt thời điểm từng tư thế, bám người dọc ga. Nền, nhân vật và mưa chạy riêng. Đổi hướng xiên và giảm sáng mưa sau `qa/first-cut.mp4`. Nhịp chân lấy từ mix cũ. Hai lượt vẽ mất khoảng 66 và 64 giây, chạy chồng thời gian. Lượt xin thêm tranh ngẩng mặt bị giới hạn quota, không sinh đầu ra. Không gọi API trả phí.
3. **Chuyển tư thế.** [RIFE](https://github.com/nihui/rife-ncnn-vulkan) v4.6 sinh lỗi bóng tay trên nền xanh. Thử thêm rife-anime ở 544 px, v4.6 ở 288 và 160 px. Trong `qa/arms*/out`, xem hình 010 và 014 để thấy nắm tay biến mất hoặc nhân đôi. Loại tất cả hình nội suy tay chạy. Thử cầu nối 7→6→8 trên tấm echo và thấy mũi nhòe. Chọn 7→6→5→8→9 qua tư thế mắt khép. [cut.py](cut.py) điều chỉnh nhịp lên xuống, chân và hạ tay khi tàu rời đi. Cần thêm hình vẽ chính xác ở quãng cổ tay đi ngang ngực và một lớp tóc có điểm dừng riêng nếu tiếp tục.
4. **Nét.** Trên Intel Iris Xe, thử Lanczos, [Anime4K](https://github.com/bloc97/Anime4K/tree/7684e9586f8dcc738af08a1cdceb024cc184f426/glsl) Restore CNN M + Upscale CNN x2 M qua FFmpeg libplacebo, và [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) realesr-animevideov3 ×3. Hình so ba cột `qa/detail-rgb.png` dùng echo 001, glass 021, platform 019 trước ghép. Đường yuv444p ra xanh ở máy này, đã đổi sang RGBA và so lại. Chọn Real-ESRGAN vì nét mắt rõ hơn, trộn 76% kết quả với 24% nguồn phóng Lanczos trước mưa, trừ cảnh chạy dùng bản phục hồi đặt trên nền riêng. Ba lượt GPU 144, 54, 6 ảnh kể cả các ảnh bị loại mất 129,41 + 48,22 + 6,12 giây. Không suy ra chất lượng chung hay thời gian dựng video khác từ phép thử này.

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## Kiểm chứng và lưu trữ

Đã nghe riêng toàn bộ mix và tiếng giải mã từ MP4. Âm giải mã PCM của R4, bản thử và A/B giống hệt. Master 8 giây, 1632×918, 24 fps, -16,43 LUFS, -3,35 dBTP. Chromium phát 1× có tiếng, 192 khung, 0 rơi. Xem mẫu hình khi phát và kiểm riêng các đoạn chuyển tư thế. Không có quan sát liên tục đồng thời hình và tiếng hoặc đánh giá độc lập mới. Không ghi PASS cho điều kiện đó. V0.2.1 review trả `artistic FAIL`. Gate từ chối vì approval còn BLOCKED (`review identity`). Không chạy deliver.

- Đọc lại tại máy dựng từ thư mục project bằng `Push-Location runs/last-train`, `python -B ../../v2/last-train/audit.py`, `Pop-Location`. Kiểm hash nguồn, danh sách 192 khung vào, audio, số đo, log, trạng thái từ chối. Không thực hiện duyệt tự động.
- Mã dành cho ca thử này. Để tái dựng cần dữ liệu local gồm `../production-check/anim`, `../production-check/reel4`, RIFE v4.6 trong `../anime-study/tools`, `art/`, `raw/`, Python với NumPy, SciPy, Playwright Chromium, OpenCV, FFmpeg và GPU Vulkan. Kiểm tra hash trong record trước khi chạy. Dùng thư mục chạy mới cùng cấp với `qa/` và `new/` trống. Thứ tự là guide, dùng đúng tấm sprint và station đã lưu, restore, plates, contact, track, cut, stage, các bước studio preview đến review và gate theo hướng dẫn dự án. Sau khi có master, compare tạo A/B. trial và arm_test là đối chứng tùy chọn. Không chạy lại trên bản đã kiểm.
- Lưu video, tài nguyên, log và bằng chứng gốc tại máy. Bản Git có mã ca thử, chỉ dẫn vẽ do agent soạn và số đo, không đủ tái tạo từng pixel nếu thiếu tấm vẽ local. Kỹ thuật ở đây là thử nghiệm tùy chọn. Không đổi workflow chung.
