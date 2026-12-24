---
name: qa
description: Tách hai quyết định
---
# Tách hai quyết định · V0.2.1

- Đầu vào — master có hash.
- Điều kiện — đọc được đầu vào và xác định phạm vi. Với bản thử nội bộ, thiếu giấy phép ghi UNKNOWN, không chặn vì lý do này.
- Thao tác — Giải mã đầy đủ, so stream, frame, tiếng, chữ với profile. Xem từng shot và nghe bản cuối nếu có tiếng. Ghi mốc và nhận xét có thể kiểm chứng.
- Đầu ra — technical.json và observations.json, artistic.md và trạng thái approval.json.
- Kiểm — Cả hai đúng revision và hash, VERIFIED PASS. N/A cần lý do.
- Dừng khi thiếu kiểm bắt buộc ghi NOT_TESTED BLOCKED.
- Thay thế — dùng người duyệt hoặc máy đo khác.
- Chép review-form.json thành observations.json. Đối chiếu brief, từng shot, từng required đúng hash và mốc, phụ đề và trọn tiếng master nếu có. Với text so cả điều kiện trong lời và chữ. Với ảnh so nhận diện và ký hiệu. Với bản thu, clip so người nói, sự kiện và đoạn. Mỗi check ghi verdict PASS, FAIL hoặc BLOCKED, evidenceLevel và finding. Không suy verdict từ câu chữ. Chạy review cả khi có lỗi. Chỉ VERIFIED PASS đầy đủ mới duyệt.
- Đánh giá đúng mục tiêu của brief. Kiểm thao tác có làm theo được, thời gian đọc, nhận diện và chuyển động chủ thể nếu liên quan. Phân biệt mẫu theo mốc, phát lại 1× và xem nghe liên tục. Đối chiếu log, sample và kết quả ở engine:sN. Không suy chất lượng từ FPS, bit rate hoặc exit code.

<a id="continuity"></a>

## Anti-AI-Slop & Continuity

Xem master ở 1×, kể cả lúc chuyển ý trong cùng một shot. So khung trước, giữa và sau điểm nghi vấn. Chấm theo brief ngay trong `checks` có sẵn.

| Mục | Ghi `VERIFIED` + `FAIL` khi quan sát thấy |
|---|---|
| Mạch kể · `brief` | Lời lặp lại hình làm mất nhịp, bước ngoặt thiếu nguyên cớ hoặc đoạn kết bỏ rơi câu hỏi đã hứa trả lời. |
| Liền mạch · `shot:sN` | Đề bài cần thấy quá trình nhưng chỉ có các slide tĩnh đổi qua zoom hoặc fade. Với one-take, cảnh mới thay trọn cảnh cũ, không thấy vật hay hành động nào dẫn sang. |
| Điểm nhìn · `shot:sN` | Chữ dồn dập không kịp đọc, hiệu ứng che chi tiết hoặc các lớp cùng lắc, trôi, lóe sáng ở mọi nhịp khiến điểm nhấn bị chìm. |

Ghi mốc hai phía và tác động trong `finding`. Ví dụ “Ở f88 tay còn kéo, đến f104 khóa đã mở. Người xem không thấy cách gỡ vải.” Với `shot:sN`, điền thêm `frame` thuộc shot đó. Thiếu quan sát bắt buộc thì `NOT_TESTED` + `BLOCKED`. Đừng đánh trượt chỉ vì có cú cắt, khung nghỉ để đọc hay hiệu ứng trang trí.
