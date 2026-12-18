# Thử nghiệm chuyển động trên V0.2.1

Ngày 18/12/2026 · Từ mã 4259174. [Checklist](CHECKLIST.md) được chốt trong commit 24b0d01 trước khi sản xuất. [Đề bài](BRIEFS.md) ghi các giả định và nguồn. Bốn bản dựng nội bộ qua preview, approve, render, QA, review, gate, deliver và verify bằng studio hiện hành. Các phép đo chuyên biệt chạy riêng trên MP4. Chỉ kết luận về những bài đã thử theo R7. Không thay đổi chức năng production.

| Bài | Kết quả thử | Phạm vi đã kiểm |
|---|---|---|
| [Đốm nắng cuối ngày](evidence/A1.json) | VERIFIED PASS | Anime 4 shot, 12 giây, 24 fps. Vẽ lại 288 khung bằng đường cong, tư thế tay giải theo điểm đích, ngón tay, vai, tóc, khăn, mí mắt và nét mặt biến đổi theo nhịp riêng. |
| [Lời hẹn](evidence/L1.json) | VERIFIED PASS với hai câu | Cận mặt, 6 giây ở 60 fps. Mốc âm vị từ cùng lượt tổng hợp giọng Việt, 23 lần kiểm trên AAC và hình đã giải mã. |
| [Cung nắng](evidence/D1.json) | VERIFIED PASS cho chuyển động 3D vật thể | Cảnh 6 giây 30 fps, camera chuyển vị trong không gian, bóng nảy, tia phản chiếu, ánh sáng và che khuất. Chất liệu mang tính đồ họa. |
| [Bước xoay](evidence/M2.json) | VERIFIED PASS cho tái hiện chuyển động đã thu | Hoạt hình từ 05_11, 148 frame 30 fps, một cú xoay có bước ngang và hạ người. Mẫu nhân vật hình học. |
| Sinh video native | BLOCKED trong phiên, kết quả sinh NOT_TESTED | Danh mục công cụ của phiên có image_gen, không có đầu gọi sinh video. Không có lời gọi sinh video native nào. Không suy ra quyền truy cập ở phiên khác. |
| Điện ảnh như quay người thật, tạo động tác người tùy prompt | NOT_TESTED | Vật liệu, hoạt họa gương mặt 2D và dữ liệu thu sẵn chưa chứng minh hai khả năng này. |

## Xem tại máy

Từ gốc repo mở các tệp dưới `runs/frontier/`. ZIP nội bộ `frontier-internal.zip` gồm năm MP4 và bằng chứng rút gọn. Bốn gói có đầy đủ nguồn, các ảnh kiểm và manifest nằm ở `internal/jobs/<ID>/revisions/<ID>/variants/main/`. Không đăng media, dữ liệu BVH, giọng, model hay thư viện lên Git. Chỉ ghi nhận thông tin quyền có sẵn. Công bố cần quyết định riêng.

| Đường dẫn | Cách đọc |
|---|---|
| `A1/master.mp4`, `hand.jpg` | Xem chuyển động toàn cảnh và 12 khung liên tiếp 165–176 khi đỡ ánh sáng. |
| `4-vs-24.mp4` | Cùng đoạn 6–11 giây từ A1 và cùng nhạc. Trái giữ một hình qua 6 frame. Phải giữ đủ 24 hình mỗi giây. Cả hai nửa đều được mã hóa 24 fps. Đây là đối chứng dựng từ cùng cảnh, không đại diện cho mọi tác phẩm anime. |
| `L1/master.mp4`, `visemes.jpg` | Xem hai câu và các hình miệng lấy từ MP4. Ảnh đánh số frame từ 0. |
| `D1/master.mp4`, `contacts.jpg` | Nhìn đường vạch trên quả bóng, trụ gần với cửa tròn xa và chuỗi khung 26–31. |
| `M2/master.mp4`, `turn.jpg` | Xem bước trụ, đưa gối lên và xoay trong 46–70. M1 bị từ chối và giữ lại để đối chứng. |

## Nhận xét và phép đo

**Anime.** Khi dựng lại riêng nhân vật trên nền trơn, giữ cố định gốc thân và bỏ thay đổi góc máy, hạt và đốm sáng, cửa sổ mặt và tay vẫn thay đổi ở mọi khung. Với ngưỡng chênh hơn 16 mức ít nhất một kênh, trung vị 2.077 pixel và tối thiểu 352 pixel thay đổi ở ảnh thử 640×360. Từng giây có 24 bản vẽ khác nhau. Số này có cả cử động nhỏ, không đồng nghĩa 24 tư thế lớn do họa sĩ vẽ tay. Nháp đầu hở mép ở cú máy cuối. Đã mở rộng nền và sửa nét chớp mắt trước duyệt. Ba điểm cắt giữ hướng nhìn. Còn hạn chế ở góc mặt, khuỷu tay và độ nổi của đốm sáng khi qua vùng mặt trời. Đếm chênh lệch trung bình BGR trên một mức mỗi chuyển khung ở clip đối chứng, nửa trái có 19/119 lần và nửa phải 119/119. Cảnh so sánh được kiểm riêng, không dùng làm master.

**Tiếng Việt.** [phonemes.py](phonemes.py) gắn thêm đầu đọc /Ceil vào bản ONNX trong RAM. Số mẫu cộng theo token phải khớp tuyệt đối PCM trước đổi tần số. Dùng nhóm âm và giữ khẩu hình qua ký hiệu độ dài, dấu và trọng âm. Tìm vị trí hai take trực tiếp trong AAC, tại sample 24.000 và 132.000 của 48 kHz. Phân loại hình môi ở giữa các âm m/b, a, i/e/ɛ và o/u/ɔ, cho phép sai 2 frame. Cột events lần lượt là frame tham chiếu, âm, hình đích, hình đọc tại mốc, độ lệch gần nhất hoặc null, rộng và độ dày giữa môi theo pixel. Mốc âm lấy từ chính TTS. Độ chính xác trên bản thu ngoài chưa được đo. Bộ đo đầu tiên dùng chiều cao hộp bao, đếm sai 9 môi khép do nụ cười cong. Giữ lại kết quả cũ cùng hash master. Sau khi đo độ dày vùng giữa gồm nét, răng và lưỡi, 23/23 mốc đúng ngay frame tham chiếu. Dịch chuỗi quan sát 5 frame làm trượt 20 mốc. Đổi cặp nhãn khép/mở và tròn/bẹt làm trượt 19 mốc. Đây là đối chứng trên chuỗi đọc từ phim. Giọng tổng hợp còn đều, chưa kiểm mọi âm, góc quay hay giọng khác.

**Kiểm lời thoại mới.** Khóa SHA-256 của hình học, bộ đo và mã tổng hợp trước khi thử hai câu mới “Bố mua bí đỏ cho mẹ” và “Bé Mai ôm mèo bên bờ biển”. [Đối chứng](holdout.py) khớp thêm 24/24 mốc. Sai 16 mốc khi dịch, 23 khi tráo. Đã xem đủ các vùng môi và nghe lại AAC. Tệp `held/master.mp4` là đoạn kiểm định riêng, không tính thành bản giao thứ năm.

**Vật thể.** [atrium.cpp](atrium.cpp) bắn tia từ máy ảo, kiểm giao điểm với mặt cầu, trụ, sàn và phông xa. Chiếu ngược tâm bóng đỏ trên MP4 theo thông số camera và so thời điểm rơi tự do tính độc lập. Chín điểm chạm còn tách được với ngưỡng biên độ 1,8 cm có sai lệch tối đa 0,481 frame. Tám đỉnh nảy giảm từ 1,098 m tới 0,033 m. Năm nhịp cuối nhỏ và sít, không xác minh riêng từng đỉnh bằng hình. Bộ dò audio đầu tiên tính thêm tiếng vang. Sau khi tách đỉnh yếu hơn 22% đến sau 74–80 ms theo đuôi vang 77 ms trong bản phối, thu được 14 tiếng chạm, lệch tối đa 0,067 frame so với dự đoán. Giữ cả thời điểm đỉnh thô. Dịch 5 frame bị phát hiện. Có cảm giác chiều sâu, các trụ che khuất phông, bóng và phản chiếu di chuyển theo điểm nhìn. Ánh sáng và cảnh quan vẫn cách điệu, mix khá nhỏ ở −29,67 LUFS.

**Chuyển động cơ thể.** [pose.py](pose.py) đọc chuỗi quay ZYX phân cấp 3D. [dance.py](dance.py) chiếu các chi lên hình 2D. M1 có tư thế chuẩn BVH ở frame đầu nên tay phải nhảy 16,51 đơn vị. Duyệt nghệ thuật FAIL, cổng review trả lỗi. M2 bỏ mẫu chuẩn, bắt đầu từ mẫu số 1 và lấy mỗi mẫu thứ tư của chuỗi 120 Hz. Bù mặt sàn theo cực tiểu cục bộ, giữ nguyên dịch chuyển ngang. So tâm vùng đầu trên MP4 với tọa độ chiếu, 148 frame, sai số ngang trung vị 3,19 pixel. Độ dài xương giữ nguyên trong sai số số học. Ba đoạn trụ quan sát được có độ dịch chuyển ngang tối đa của gốc ngón chân bằng 0,69–0,76% chiều cao tham chiếu trong không gian nguồn. Có cả chuyển trọng tâm thật. Chưa kiểm chứng tiếp xúc tuyệt đối hoặc khử trượt toàn clip. Vẫn có khớp chồng khi xoay, không dựng da mặt hoặc quần áo thực.

**Máy thử.** Windows, 8 CPU logic, Python 3.11.9, g++ 14.2, FFmpeg 8.0.1, Skia 144.1, ONNX 1.19.1, ONNX Runtime 1.23.2, Piper 1.9.2 VAIS. Không dùng API AI trả phí. Quota và chi phí suy luận ẩn UNKNOWN. Dựng 180 PNG 3D mất 23,12 giây, khoảng 164 MB. Bộ mã hóa và quá trình tạo frame của studio ghi A1 189,75 giây, L1 237,41 giây, D1 13,63 giây ngoài bước PNG, M2 74,61 giây. Các tiến trình chạy có lúc đồng thời. Không coi đây là thời gian sản xuất trọn quy trình hoặc benchmark trên máy khác.

## Tái kiểm nội bộ

Thư mục thử được chuyển từ studies/frontier sang v2/frontier để giữ nguyên đối chiếu V0.1. Chú thích đầu measure.py còn ghi vị trí ban đầu của lần khóa mã. Dùng v2/frontier cho tất cả lệnh dưới đây. Hai đường đều ở cùng độ sâu. Chạy trên bản làm việc mới với `runs/frontier/` trống để giữ nguyên các job cũ. Lệnh g++ dưới đây dành cho Windows có MinGW-w64. Cần Python cùng các phụ thuộc [V0.2.1](../../README.md), [Piper và cặp model đã ghim](../../studies/01/voice/README.md), FFmpeg, ffprobe.

```powershell
Set-Location v2/frontier
python -B -m pip install --target ../../runs/frontier/lib --no-deps skia-python==144.1 pybind11==3.1.0
$env:PYTHONPATH=(Resolve-Path ../../runs/frontier/lib).Path+';'+(Resolve-Path ../../runs/vo/libs).Path+';'+(Resolve-Path ..).Path
# Cần onnx 1.19.1 và onnxruntime 1.23.2 khi chạy bài L.
curl.exe -fsSL https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/09a07f54f3bbb58797325f009282d0b2048a2871/data/005/05_11.bvh -o ../../runs/frontier/05_11.bvh
python -B pose.py
g++ -std=c++17 -fopenmp -O3 -ffast-math atrium.cpp -o ../../runs/frontier/atrium.exe
python -B plate.py
python -B phonemes.py
python -B stage.py D D1
python -B stage.py M M2
python -B stage.py A A1
python -B stage.py L L1
```

Kiểm mã thoát từng lệnh. [stage.py](stage.py) tạo đầu vào thử nghiệm cố định. Nhánh creative mô tả phần đồ họa nguyên bản. BVH là dữ liệu khớp được kiểm riêng bằng hash trong pose.py, các kiểm tra R7 ở [measure.py](measure.py) độc lập với danh sách sources của studio. Không dùng creative để thay thế tư liệu thật. Nghe take trước khi duyệt. Với từng thư mục A1, L1, M2 và D1 dưới runs/frontier, dùng [quy trình studio](../../AGENTS.md) từ preview tới qa. Trở về v2/frontier sau khi có master.

```powershell
python -B measure.py A1 L1 M2 D1
python -B holdout.py
```

Mở cả ảnh và audio giải mã. Điền phiếu mới trước review, gate, deliver và verify. Để giữ media ngoài Git, chép nguyên tools đã kiểm sang runs/frontier/internal, dùng bản studio ở đó để deliver từng job theo đúng ID. Dùng studio hiện hành kiểm lại gói. Hồ sơ chụp ở lần nghiệm thu ban đầu gồm M1 bị loại và kết quả đo môi cũ. [evidence.py](evidence.py) tổng hợp từ bộ local đầy đủ đó, không cần để dựng lại và không tự phê duyệt. Nhật ký hồi quy và hash ghi theo lần thử. Tốc độ, waveform và hash tái dựng có thể thay đổi theo môi trường.


## Đối chiếu bản đang vận hành

[Hồi quy V0.1](evidence/v01.txt) đạt 18/18 test và hai lần render 24 giây 1080p30 từ bản xuất sạch. [Kiểm V0.2](evidence/v02.json) đối chiếu 587 tệp và hai master lịch sử. Không sửa engine, skill, SPEC hay tiêu chí nghiệm thu sản phẩm. Không tự đánh dấu R7 đã hỗ trợ trong sản xuất.
