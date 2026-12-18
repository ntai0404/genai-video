# Nghiệm thu V0.2 · 17/12/2026

Bản ghi dưới đây thuộc V0.2. Xem [nghiệm thu V0.2.1](FIX-0.2.1.md) để xem chín nhóm kiểm thử, bản R2 nội bộ và phạm vi phê duyệt.

## Phim mới

| Đầu ra | Kỹ thuật VERIFIED PASS | Duyệt nghệ thuật VERIFIED PASS |
|---|---|---|
| [Miếng vá trên trăng](jobs/moon/revisions/r2/variants/main/master.mp4) | [432 frame, 1280×720, 24 fps, 18 s](jobs/moon/revisions/r2/variants/main/technical.json). AAC mono 48 kHz. −23,60 LUFS, −4,51 dBTP. Mix và từng stem đo độ lệch 0 sample qua tương quan. | [36 mốc từ bản giải mã](jobs/moon/revisions/r2/variants/main/frames.jpg), [nhận xét](jobs/moon/revisions/r2/variants/main/artistic.md). Nghe đủ 18 s từ MP4 qua PCM mono 16 kHz. Kể chuyện, thoại, tiếng rách, nhạc gảy, nhịp kim và tiếng cười. |
| [Khe hẹp](jobs/gap/revisions/r1/variants/main/master.mp4) | [450 frame, 720×1280, 30 fps, 15 s](jobs/gap/revisions/r1/variants/main/technical.json), một shot, chỉ video. [Theo dấu áo đỏ](gap-track.json) đủ 450 frame. | [37 mốc](jobs/gap/revisions/r1/variants/main/frames.jpg), [20 chi tiết tiếp xúc](gap-contact.jpg), [nhận xét](jobs/gap/revisions/r1/variants/main/artistic.md). Xem các lần đổi vách, mảnh đá, lộn, nhún và thu sàn về nét đen. Không tiếng, không chữ theo yêu cầu. |

Giải mã toàn bộ bằng FFmpeg và kiểm hình từng frame bằng OpenCV. Đánh giá thị giác trực tiếp dùng mẫu theo timeline, không khẳng định đã xem liên tục ở tốc độ thường. Kiểm áo đỏ đếm tối thiểu 200 pixel R > 160, G < 90 ở mỗi frame. Ba màu của B là bảng màu nguồn. Nén H.264 4:2:0 làm đổi màu pixel biên.

## Độc lập với fixture

- [Đóng băng](freeze.json) tại 47c8638 trước khi giao vai trò độc lập [chọn đề](holdout.json). Đề 3D đầu tiên bị chặn theo R7, chưa sản xuất. Thay bằng đề khác trong phạm vi. Không sửa công cụ sau khi biết đề. Checklist gồm tình huống mới, bố cục và tài sản riêng, timeline riêng, master mới, khác mục tiêu, khung hình và âm thanh. [Mã kiểm sau sản xuất](acceptance_check.py) và [kết quả](M6.json) đối chiếu 587 tệp trước mốc, trừ checklist đang cập nhật. Hash khác chỉ là một phần bằng chứng.
- A dùng chất liệu giấy như khảo sát 06. Bối cảnh khu tập thể mới do công cụ sinh ảnh native tạo một lần. Năm shot có sự cố, phản ứng, ném, đặc tả đường kim và kết. Không lấy bố cục chữ 02/06, nhân vật 04/05, ảnh ga tàu 01/07, nhân vật cáo hay đường dựng các study. Trăng là nhân vật bị rách và được vá, không dùng cảnh hay sơ đồ nhật thực. Biên cắt 108, 180, 240, 336. Chỉ dẫn xuất kỹ thuật trộn 03, dò khoảng nghỉ và dựng lớp từ các PoC.
- B dùng cơ cấu khớp 2D tự viết, quỹ đạo đạn đạo, 9 lần vượt khe và xoay một vòng. Không dùng template dọc khảo sát 05, study cà phê, rig cũ, cảnh chim hay cảnh máy phát. Một trục máy đi lên, ba màu và âm bản trắng khác hẳn cắt cảnh, lời kể và chất liệu A.
- [A bản đầu](jobs/moon-first/revisions/r1/variants/main/master.mp4) và [sổ sửa](revision-A.json). Dời lời bé 350 ms để gần nhịp tung vải. Kiểm lại chữ, khoảng nghỉ miệng, mix và hai quyết định trên master mới. Thử gắn phê duyệt cũ bị chặn. Đo 16 cửa sổ nghỉ đóng miệng trên bản cuối. Tái dùng take gốc và ảnh của chính phim A trong revision. Một lần tạo nền và ba take mới cho cả hai revision. Nhật ký trong gói R2 giữ xuất xứ, không cộng lại thành lần gọi mới. B chỉ dùng sáng tác mã native và dựng local. Quota và tổng lượt suy luận nội bộ UNKNOWN.
- [Hồi quy cuối](M6-regression.txt) độc lập E2E. [Bằng chứng mốc trước](M5-gates.txt) gồm kiểm thiếu biến thể. Chạy lại từ v2 bằng `python -B acceptance_check.py`. Với mỗi phim mở manifest.json cạnh master, đọc restore.md. Kiểm hash trong môi trường tương ứng trước khi chạy mã.

## Phạm vi kết luận

VERIFIED trên máy hiện tại cho hai đề, với người hoặc agent viết nội dung và xem nghe. Hai bộ dựng hình đã dùng ở M5 là Pillow và OpenCV, cùng encoder FFmpeg. Thay provider, OS, renderer bất kỳ vẫn là INFERRED. Không cần API AI trả phí ngoài.

Giọng A dùng Piper VAIS cùng model đổi tốc độ cho hai vai. Cười cách điệu và âm sắc đàn tranh tổng hợp, chưa đạt thu âm thật. Không xác nhận lip-sync âm vị từ kiểm nghỉ. Cú đổi hướng B khá gắt ở tiếp xúc và có chủ ý đồ họa. Native video, 3D, âm vị và chuyển động chân thực nâng cao vẫn NOT_TESTED. Gói phục vụ đánh giá nội bộ, không chứng nhận quyền thương mại. Quyền và phục hồi font, model tham chiếu [ghi chú tiếng Việt](../studies/01/voice/README.md).
