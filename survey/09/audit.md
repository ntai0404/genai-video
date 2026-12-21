# 09. rea-video — Phân tích video và thử sửa bản dựng lại

**Dùng được một phần.** [Báo cáo Word kèm hình so sánh](rea-video.docx) và [số đo độc lập](evidence.json). Kiểm ngày 21/12/2026.

## Phạm vi

VERIFIED qua mã. [JuneYaooo/rea-video 95127562](https://github.com/JuneYaooo/rea-video/tree/951275620a906f2aa16bd071af1c50aecc89be0d) trùng chính tả kể cả dấu nối, tên gói và CLI, v0.1.0 Apache-2.0. [README và ví dụ](https://github.com/JuneYaooo/rea-video/blob/951275620a906f2aa16bd071af1c50aecc89be0d/README.md) bắt đầu từ phim có sẵn. Ảnh bài đăng không chỉ rõ tác giả. [CLI](https://github.com/JuneYaooo/rea-video/blob/951275620a906f2aa16bd071af1c50aecc89be0d/rea_video/cli.py#L1028) tách decompose, summary, code-remake và nhánh Capsule Cinema. Không cần lập trình để chạy lệnh phân tích. Tạo đầu vào mới và đổi thiết kế do người dựng làm.

Tôi chuẩn bị hai MP4 12 giây, 24 fps, ba thẻ tĩnh từ [hướng dẫn Android](https://support.google.com/android/answer/7664692?hl=vi) và [biểu tượng Google](https://github.com/google/material-design-icons/tree/master/src) brightness_6, timer, nights_stay ([Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0)). Đổi nội dung ý hai và CSS một lần trước khi tạo bản dọc bằng Playwright và FFmpeg. Mỗi bản gồm hai biên thật ở 4 và 8 giây. Không cung cấp biên cho công cụ.

| Chức năng | Đầu vào và phần làm tay | Kết quả tự động | Trạng thái |
| --- | --- | --- | --- |
| Tách cảnh | MP4 ngang 960 × 540, dọc 540 × 960 | 3 cảnh mỗi bản. Cả 4/4 mốc khớp, không thừa. report.html, report.md, storyboard.jpg, breakdown.json, VIDEO.md và thư mục frames | VERIFIED |
| Nhận dạng phương pháp | Ba cảnh HTML tĩnh mỗi bản | 6/6 gắn code_render. Kết luận khớp với cách làm ở hai đầu vào, không phải độ chính xác tổng quát | VERIFIED |
| Tạo bản dựng lại | Hai thư mục đã phân tích | [code-remake](https://github.com/JuneYaooo/rea-video/blob/951275620a906f2aa16bd071af1c50aecc89be0d/rea_video/code_remake.py) xuất code/spec.json, render.py và remake.mp4. So điểm hình 0,999 và 0,998. Chữ tiếng Việt còn dấu dưới dạng ảnh, 6/6 lớp là cutout PNG, text=null | VERIFIED |
| Sửa ý thứ hai | Tự đổi 7 từ thành 16 từ, đặt biểu tượng bên trên | Nguồn dọc không tràn. Bản dựng giữ ngắt dòng chưa đẹp. Không xác nhận tự dàn lại, sửa chữ trực tiếp hay tạo phụ đề tiếng Việt | VERIFIED cho ảnh và cấu hình, NOT_TESTED cho OCR |
| Kéo dài cảnh | Tự sửa biên 8 thành 10 và tổng 12 thành 14 trong bản sao spec.json | render.py xuất MP4 336 hình. Kiểm mốc 96 và 240. Lần chỉnh và render 27,244 s | VERIFIED |

Kiểm riêng sai lệch tuyệt đối trung bình sau giải mã FFmpeg sang gray 8 bit, trên mọi điểm ảnh của 288 khung mỗi bản. Phát hiện biên bằng trung bình chênh lệch tuyệt đối hai hình liên tiếp lớn hơn 15 trên 255. Phát tự động ở 1×, xem hình theo mốc 2, 6 và 10 giây. Video không tiếng. Điểm tương đồng cao không chứng minh tự viết kịch bản, tạo chuyển động mới hoặc hiểu nghĩa.

## Tái kiểm trong runs/s8

Python 3.11.9, NumPy 1.26.4, FFmpeg 8.0.1, Pillow, PyYAML, ONNX Runtime 1.23.2. Cài riêng videomd 1.2.0 và opencv-python-headless 4.11.0.86 hết 8,041 s. Tạo video nguồn 5,156 s và 4,173 s. Phân tích và dựng lần lượt 44,736 s và 64,050 s chưa cộng chuẩn bị. UNKNOWN công viết, tải mã, RAM đỉnh và quota native. Không có đối chứng thời gian V0.2.1 tương đương.

~~~powershell
$env:PYTHONPATH="$PWD/deps9;$PWD/09"
$env:REA_VIDEO_HOME="$PWD/home9"
foreach ($n in 'tips','tall') {
  python -B -m rea_video --lang en decompose "$n.mp4" -o $n --no-vlm --no-stems --no-ocr --no-asr --no-speakers --no-moments
  python -B -m rea_video --lang en summary "$n/breakdown.json"
  python -B -m rea_video --lang en code-remake $n
}
python -B tall/code/render.py tall/code/long.json -o extra.mp4
python -B verify09.py
~~~

Hai lần gọi summary ban đầu truyền thư mục thay vì breakdown.json, lỗi PermissionError. Đã sửa tham số và kiểm lại đúng hai log *-summary-ok.log. Giữ mã thoát lần đầu trong evidence.json. verify09.py dùng hai bản sao byte-for-byte tips-copy.mp4 và tall-copy.mp4.

NOT_TESTED cho tách stem, thoại, tạo nhạc, nhận dạng phụ đề, nhận dạng cảnh phim thật và tái dựng qua API. [Cờ CLI](https://github.com/JuneYaooo/rea-video/blob/951275620a906f2aa16bd071af1c50aecc89be0d/rea_video/cli.py#L1032) có OCR, ASR và tác vụ phụ thuộc model. Không thử nhánh gửi hình ra ngoài. INFERRED nên dùng khi cần lấy biên và so bản dựng với video mẫu. Với yêu cầu mới hoặc chữ thay thường xuyên, tiếp tục giữ nguồn bố cục có thể sửa trong genai-video.
