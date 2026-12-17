# 01 · gpt-image-skill

**PASS · nhánh native** · [GENEXIS-AI/gpt-image-skill @ 3be04a680](https://github.com/GENEXIS-AI/gpt-image-skill/tree/3be04a680fc7a1b10e810687699f36d7eb2db2ae)

Không thấy tệp LICENSE trong 15 file của commit. Không phân phối lại mã upstream.

Chọn repo trùng tên và mô tả sử dụng ChatGPT subscription. SKILL.md dòng 3, 14–20 ưu tiên image_gen có sẵn. Bridge gpt-image/scripts/gpt_image.mjs dòng 325–345 phân biệt loại xác thực. Đã kiểm tra cú pháp bằng `node --check`, chưa chạy bridge, không đọc auth hay đổi cấu hình.

Codex gọi image_gen native một lần với brief nhân vật nữ áo mưa vàng, tàu ven biển lúc hoàng hôn, máy bay giấy. Đã xem [ảnh gốc](station.png), kiểm bằng `ffprobe -v error -show_entries stream=codec_name,width,height -of json station.png` → [PNG 1672×941](probe.txt), SHA-256 2BCE1960C0A159A5E3CD7205CFC6BC6B5982A76E5090D1775C053603003AB5A0. Ảnh có đúng chủ thể và phụ kiện. Đây là ảnh đơn, chưa kiểm độ nhất quán nhiều shot hay chuyển động. Đầu ra dùng được trong editor local. V0.1 chặn src nên không tự nhúng ảnh ngoài.
