# 08. OpenMontage — Cắt đúng đoạn, cần duyệt cảnh

**Dùng được một phần.** [Báo cáo Word kèm trích hình](OpenMontage.docx) và [số đo, truy vấn và SHA-256](evidence.json). Kiểm ngày 21/12/2026 trên Windows, Python 3.11.9 và FFmpeg 8.0.1. Chỉ đánh giá từng công cụ gốc. Không đăng nhập dịch vụ AI.

## Đúng đối tượng và đường đi của dữ liệu

- VERIFIED qua GitHub. Chọn [OpenMontageInc/OpenMontage, 4daa0566](https://github.com/OpenMontageInc/OpenMontage/tree/4daa0566053be270ee6109dee0b0c940bcce7301) theo tên, tác giả và bài toán dựng montage. AGPL-3.0. [nPowers/openmontage](https://github.com/nPowers/openmontage) là fork. Ảnh bài đăng không có URL để xác nhận tuyệt đối.
- VERIFIED qua mã. [Ví dụ nhận clip](https://github.com/OpenMontageInc/OpenMontage/blob/4daa0566053be270ee6109dee0b0c940bcce7301/README.md#L128), [clip-factory](https://github.com/OpenMontageInc/OpenMontage/blob/4daa0566053be270ee6109dee0b0c940bcce7301/pipeline_defs/clip-factory.yaml) và [documentary-montage](https://github.com/OpenMontageInc/OpenMontage/blob/4daa0566053be270ee6109dee0b0c940bcce7301/pipeline_defs/documentary-montage.yaml#L43) khác nhau. Luồng cuối nhận brief, có năm bước từ ý tưởng tới phối hình. Lời kể tùy chọn. Agent chọn clip, quyết định chỗ cắt, nhạc, lý do và duyệt theo bước. YAML yêu cầu tránh trùng ID. Composer nhận edit_decisions và asset_manifest. VideoStitch chỉ là công cụ tùy chọn.
- VERIFIED qua mã. [CorpusBuilder](https://github.com/OpenMontageInc/OpenMontage/blob/4daa0566053be270ee6109dee0b0c940bcce7301/tools/video/corpus_builder.py#L513) truy vấn nguồn stock qua mạng, tải, trích khung và lập chỉ mục. Một số nguồn cần khóa. [Corpus](https://github.com/OpenMontageInc/OpenMontage/blob/4daa0566053be270ee6109dee0b0c940bcce7301/lib/corpus.py#L45) lưu nguồn và đường dẫn. Chưa xác nhận tự duyệt thư mục tùy ý, xuất dự án Premiere/Resolve hay tự bám lời kể. Chưa chạy toàn hệ thống, gọi dịch vụ tạo nội dung hoặc thử kho trực tuyến của repo.

## Đối chứng thực nghiệm

| Công việc | Đầu vào và thao tác | Đầu ra và nhận xét | Mức |
| --- | --- | --- | --- |
| Chọn cảnh | Tôi đăng ký C, X, A, B, mỗi clip 5 hình, không tag. Thêm lại cùng ID C | 4 bản ghi duy nhất. Xếp đầu đúng 0/3 câu Việt, 2/3 câu Anh. Điểm cosine không biểu thị xác suất | VERIFIED |
| Kiểm tra và nối | validate và stitch nhận đủ bốn clip | Validate chấp nhận. MP4 dài 20 giây giữ cảnh thừa, khớp 480/480 hình. Lặp A vẫn có 2 A, thiếu Z trả lỗi | VERIFIED |
| Dựng và sửa | Tôi chọn ba khoảng, bỏ X, xếp A B C, đổi A thành D. Công cụ tự cắt và nối | 15 giây mỗi bản. Cắt A B C tổng 4,274 s, ghép 0,497 s. Cắt D và ghép lại 1,699 s. R1 3.295.635 byte, R2 3.437.145 byte | VERIFIED |
| Giữ nguồn | So SHA-256 từng khung YUV420p giải mã với clip đã cắt, sau đó so R1/R2 | Khớp 360/360 mỗi bản, 0/120 khung trùng ở cảnh thay, 240/240 ở phần còn lại. Điểm vào và URL do bộ thử lưu riêng, MP4 không thay sổ dựng | VERIFIED |

Tải [video gốc](https://commons.wikimedia.org/wiki/File:How_Nomads_prepare_Moroccan_tea.webm) 15.545.229 byte mất 7,257 s. Tác giả مصطفى ملو, trích, bỏ tiếng, ghép và thu nhỏ theo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). X là 5 giây đầu Ô vàng R3 nội bộ. Chuẩn hóa 14,352 s. Nhập hai lớp dựng 0,116 s. Tải tệp [CLIP](https://huggingface.co/openai/clip-vit-base-patch32/tree/3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268) công khai 27,577 s, model 605.247.071 byte, kiểm hash. Lập chỉ mục lần đầu 94,699 s gồm nạp model, sao chép và trích hình. Torch 2.11.0, Transformers 4.57.6 trên CPU. Có cảnh báo protobuf khi nhập nhưng hoàn thành sáu truy vấn offline. Tổng 0,575 s cho truy vấn. UNKNOWN thời gian tải mã, công viết bài, bộ nhớ đỉnh và quota native.

## Tái kiểm từ thư mục local runs/s8

Dùng bản giải nén 08b. Lệnh dưới đây ghi lại tệp thử trong thư mục làm việc. Giữ bản cũ nếu cần đối chiếu.

~~~powershell
python -B run08.py
python -B rank.py
python -B play.py raw.mp4 v1.mp4 v2.mp4 dup.mp4
~~~

VideoTrimmer.cut lấy 0–5, 14–19, 30–35 và 2–7 giây từ nguồn 640 × 360, 24 fps. VideoStitch.stitch dùng cut, auto_normalize=false. ClipSearch.rank_for_slot dùng k=4, tag_weight=0. Tôi kiểm trực tiếp hình trích theo mốc. Phát tự động Chrome 1× tách biệt với xem bằng mắt. Không âm thanh. Không kết luận về chất lượng phim hay thời gian tiết kiệm so với V0.2.1. INFERRED nên thử tìm trong kho lớn khi người dựng có thể duyệt ứng viên, chưa có lý do thay quy trình nối clip đang dùng.
