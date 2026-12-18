# Kiểm chứng mở rộng từ V0.2.1

Đề bài ngày 18/12/2026. Thử các bài chưa được kiểm chứng, nâng độ khó thực sự cho cảnh phức tạp. Gốc đối chiếu 4259174. Các ngưỡng dưới đây do người thử chọn trước khi dựng, dành riêng cho các bài này. [R7](../../.kiro/specs/genai-video-v0-2/requirements.md#r7--ranh-giới-mở-rộng) yêu cầu tách thử nghiệm khỏi vận hành. Ô đã đánh dấu biểu thị đã thực hiện phép thử, kết luận nằm ở báo cáo.

## Trước sản xuất
- [x] Kiểm công cụ AI thực có, engine 3D, giọng Việt, encoder, tài nguyên local và đường lưu. Không mở tài khoản hoặc API tính phí.
- [x] Ghi đề bài, các mốc hành động, đầu vào, nguồn gốc, phương án, phạm vi từng thử nghiệm. Giữ nguồn và video riêng với job đang vận hành.

## V · Sinh video native
- [x] Kiểm giao diện có thể gọi trong phiên. Nếu có, thử sinh một cú máy nguyên bản từ prompt, kiểm chính stream, thời gian, độ nhất quán. Nếu không có ghi BLOCKED / NOT_TESTED. Không tính render local hoặc ảnh làm bằng chứng.

## A · Anime có diễn xuất
- [x] Dựng phim hoạt hình mới tối thiểu 10 giây, 24 fps, ít nhất ba shot, nhận diện nhân vật thống nhất, có tình huống, phản ứng, thay đổi cảm xúc và kết quả.
- [x] Vẽ lại hình học nhân vật theo thời gian. Có chuyển động thân, tay, đầu, mắt và tóc hoặc trang phục trễ nhịp. Mục tiêu ít nhất 12 tư thế khác nhau mỗi giây có hành động, kiểm riêng nhân vật khi loại chuyển động máy và nền. Không tính pan, zoom, hạt, lặp khung hoặc nội suy từ vài slide.
- [x] So một đoạn cùng hành động ở mật độ thấp và cao. Xem chuỗi liên tiếp tại khoảnh khắc khó, kiểm tiếp xúc, nhảy hình, biểu cảm, âm thanh và nhịp cắt.

## L · Đồng bộ khẩu hình tiếng Việt
- [x] Dựng cận mặt nói tiếng Việt, ít nhất hai câu. Tách mốc âm vị từ giọng thật đã tổng hợp hoặc căn thủ công theo âm học, giữ bảng mốc. Kiểm ít nhất bốn nhóm hình miệng, có đóng môi, mở rộng, tròn môi và nghỉ.
- [x] Đối chiếu hình miệng trên MP4 với tiếng, sai số mục tiêu ≤ 2 frame tại ít nhất 8 mốc. Thử dịch 5 frame và tráo hình miệng để chứng minh phép kiểm bắt sai. Ghi rõ phần thủ công, độ tin cậy mốc phát âm và giới hạn tổng quát.

- [x] Thử bổ sung sau khi sửa bộ đo. Giữ nguyên mã vẽ và ngưỡng đo của L1. Dùng hai câu mới, đo tất cả mốc thuộc nhóm âm đã chọn. Ghi cả sai lệch, không điều chỉnh ngưỡng theo kết quả.

## D · Animation 3D và hình ảnh cinematic
- [x] Dựng hình học 3D thật, đèn, vật liệu, bóng, camera thay đổi vị trí, vật thể tự chuyển động và có che khuất. Kiểm parallax, chiều sâu, thứ tự gần xa, độ ổn định bề mặt, độ đọc và âm thanh.
- [x] Đánh giá riêng mức chân thực, không suy ra khả năng sản xuất người thật từ một cảnh vật thể.

## M · Chuyển động chân thực nâng cao
- [x] Thử chuyển động có trọng lực, va chạm và tiêu tán năng lượng. Trích quỹ đạo từ MP4, so với dự đoán độc lập về thời điểm chạm (±2 frame), độ cao nảy giảm và SFX (±2 frame). Kiểm âm tính có sai thời điểm.
- [x] Thử riêng chuyển động toàn thân người nếu có dữ liệu động học tin cậy. Kiểm khớp, tiếp đất và trượt chân. Không suy ra diễn xuất người thật từ vật lý vật thể.

## Kiểm và bàn giao
- [x] Duyệt nháp, âm thanh, nối cảnh. Lưu nguyên nhân và phiên bản nếu cần sửa.
- [x] Giải mã toàn bộ MP4, probe video và audio, kiểm khung đen, ảnh lặp, thời lượng, đồng bộ, nghe trọn tiếng và xem trực tiếp mẫu. Đánh giá kỹ thuật và sáng tạo riêng. Đối chiếu đối chứng âm tính.
- [x] Gắn kết quả, giới hạn, hash, nguồn, chi phí quan sát được và lệnh tái chạy với từng bài. Không dùng bằng chứng thử nghiệm để tự duyệt production.
- [ ] Rà diff, bảo toàn V0.1/V0.2.1, commit và xác minh remote cho checklist, source và bằng chứng phù hợp. Giữ gói media nội bộ tại máy.
