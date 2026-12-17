# Khảo sát sản xuất video với Codex

Bắt đầu ngày 17/12/2026 trong genai-video V0.1. Làm theo thứ tự 01 đến 07. Không thay đổi kiến trúc, SPEC, package hay source sản phẩm. Ghi kết quả theo mục trong `survey/`, giữ bản tải upstream và môi trường chạy tạm dưới `runs/`.

## Tiêu chí áp dụng cho từng mục

- Chỉ sử dụng GPT, công cụ native và subagent trong phiên Codex hiện tại cùng phần mềm multimedia miễn phí chạy local. Mạng chỉ để đọc tài liệu, tải source hoặc phụ thuộc công khai. Không đăng nhập thêm, đọc token, gọi API AI riêng hay dùng thử quota ngoài.
- Đọc mã trước khi chạy. Ghi URL, SHA, license, đường vào và dòng mã chứng minh phụ thuộc. Nếu tên repo mơ hồ, ghi lý do chọn hoặc đánh dấu chưa xác định.
- Tách chạy nguyên bản, dùng một phần, thử kỹ thuật thay thế và chỉ tham khảo. Nếu bị loại, kiểm thử điều kiện chặn thay vì chạy dịch vụ bị loại. Không dùng bản thay thế làm bằng chứng upstream chạy được.
- Mỗi PoC lưu lệnh, đầu vào, đầu ra hoặc lỗi. Với MP4 dùng ffprobe và giải mã, xem khung hình cách nhau trong thời gian, kiểm track audio và nghe mẫu nếu có. Ghi rõ phần chưa thử.
- Dấu tích phản ánh đã thực hiện phép kiểm. Kết luận PASS, PARTIAL, BLOCKED, EXCLUDED hoặc NOT TESTED ghi riêng. Không suy diễn quyền lợi hay hạn mức subscription từ một lần chạy.

## 01. gpt-image-skill

- [x] Xác định nguồn, phiên bản và license của gpt-image-skill.
- [x] Tìm SKILL.md, đường gọi tạo/sửa ảnh và cơ chế cấp quyền.
- [x] Phân biệt công cụ ảnh native, gọi API bằng key, đăng nhập dịch vụ và cách lưu ảnh.
- [x] Đối chiếu quyền, công cụ, đường dẫn và cú pháp với Codex hiện tại. Chặn nhánh cần dịch vụ ngoài.
- [x] Thử tạo một khung hình gốc bằng đường hợp lệ. Kiểm tra ảnh, kích thước, khả năng bàn giao cho bước dựng.
- [x] Lưu bằng chứng, giới hạn và kết luận tại [hồ sơ 01](survey/01/audit.md).

## 02. huashu-art-motion

- [x] Xác định nguồn, phiên bản và license của huashu-art-motion.
- [x] Đọc chỉ dẫn về art direction, tài nguyên, timeline và renderer.
- [x] Kiểm tra prompt hay mã chuyển động có phụ thuộc runtime của agent khác, font, CDN hoặc API.
- [x] Đối chiếu quyền, công cụ, đường dẫn và cú pháp với Codex hiện tại. Chặn nhánh cần dịch vụ ngoài.
- [x] Thử một chuyển động minh họa có ít nhất hai thời điểm khác nhau. Xác định phần Codex phải chuyển đổi.
- [x] Lưu bằng chứng, giới hạn và kết luận tại [hồ sơ 02](survey/02/audit.md).

## 03. doorlessai/explainer-video

- [x] Xác định nguồn, phiên bản và license của doorlessai/explainer-video.
- [x] Lần theo luồng kịch bản, phân cảnh, dựng hình, narration, phụ đề và encode.
- [x] Xác định đầu vào thay được bằng GPT, ảnh native, voice local và mốc thời gian.
- [x] Đối chiếu quyền, công cụ, đường dẫn và cú pháp với Codex hiện tại. Chặn nhánh cần dịch vụ ngoài.
- [x] Thử một đoạn giải thích ngắn, đo hình, âm thanh và đồng bộ nếu có.
- [x] Lưu bằng chứng, giới hạn và kết luận tại [hồ sơ 03](survey/03/audit.md).

## 04. cartoon-shorts-kit

- [x] Xác định nguồn, phiên bản và license của cartoon-shorts-kit.
- [x] Tìm định dạng nhân vật, bối cảnh, cảnh lặp và cơ chế giữ nhất quán.
- [x] Kiểm tra các trình tạo ảnh, video, voice, đăng bài và quyền tài khoản.
- [x] Đối chiếu quyền, công cụ, đường dẫn và cú pháp với Codex hiện tại. Chặn nhánh cần dịch vụ ngoài.
- [x] Thử hai cảnh dùng cùng nhân vật, ghi bằng chứng giữ nhận diện và chuyển cảnh.
- [x] Lưu bằng chứng, giới hạn và kết luận tại [hồ sơ 04](survey/04/audit.md).

## 05. code-cartoon

- [x] Xác định nguồn, phiên bản và license của code-cartoon.
- [x] Xác định mã tạo hình, pose, rig, animation và định dạng xuất.
- [x] Kiểm tra thư viện đồ họa, tài nguyên không đóng gói và yêu cầu máy.
- [x] Đối chiếu quyền, công cụ, đường dẫn và cú pháp với Codex hiện tại. Chặn nhánh cần dịch vụ ngoài.
- [x] Thử chuyển động nhân vật bằng code và so khung hình đầu, giữa, cuối.
- [x] Lưu bằng chứng, giới hạn và kết luận tại [hồ sơ 05](survey/05/audit.md).

## 06. code-films

- [x] Xác định nguồn, phiên bản và license của code-films.
- [x] Lần theo shot list, camera, compositing, chuyển cảnh, âm thanh và xuất phim.
- [x] Kiểm tra khả năng phân việc theo shot và ghép local, không dùng video model bên ngoài.
- [x] Đối chiếu quyền, công cụ, đường dẫn và cú pháp với Codex hiện tại. Chặn nhánh cần dịch vụ ngoài.
- [x] Thử cảnh điện ảnh có chuyển động camera hoặc nhiều lớp và đo audio nếu có.
- [x] Lưu bằng chứng, giới hạn và kết luận tại [hồ sơ 06](survey/06/audit.md).

## 07. awesome-fable-5-2-videos

- [x] Xác định nguồn, phiên bản và license của awesome-fable-5-2-videos.
- [x] Xác định đây là code, bộ prompt, tài liệu hay tập video tham chiếu.
- [x] Phân loại các ví dụ hoạt hình, anime, kể chuyện, cinematic, audio và phụ thuộc mô hình.
- [x] Đối chiếu quyền, công cụ, đường dẫn và cú pháp với Codex hiện tại. Chặn nhánh cần dịch vụ ngoài.
- [x] Thử một kỹ thuật có thể tái hiện bằng Codex và local. Nếu chỉ là danh mục, ghi riêng kết quả kiểm kê và bản thử độc lập.
- [x] Lưu bằng chứng, giới hạn và kết luận tại [hồ sơ 07](survey/07/audit.md).

## Tổng hợp

- [x] So sánh 7 mục theo năng lực, giới hạn, chi phí ngoài và mức tương thích.
- [x] Đối chiếu V0.1 với hoạt hình, anime, storytelling, cinematic, voice-over, dialogue, BGM, SFX, sync.
- [x] Đề xuất quy trình sản xuất bằng Codex và local, tách rõ đề xuất với năng lực đã chạy.

## Kết quả 17/12/2026

Mỗi hàng có hồ sơ ở trên với SHA upstream, cách chạy và giới hạn. Các lệnh chạy từ thư mục survey tương ứng, clone tại runs/upstream/01 đến 07. Không dùng dịch vụ AI ngoài Codex. Không suy ra miễn phí vô hạn hoặc quyền thương mại từ việc chạy được. Chưa đo hiệu quả phân việc subagent.

| Mục | Đã chạy trong phiên | Giới hạn |
|---|---|---|
| 01 | [Ảnh anime](survey/01/station.png) bằng image_gen native | Chưa thử bridge hay nhất quán giữa các ảnh |
| 02 | [Chữ động 5 s](survey/02/motion.mp4) bằng renderer gốc | Một kiểu, không tiếng, chữ lặp |
| 03 | [Giải thích 8 s](survey/03/voices.mp4) có hai giọng, nhạc, SFX | Thay giọng mặc định bằng Windows SAPI tiếng Anh |
| 04 | [Gấu vẫy tay 5 s](survey/04/hello.mp4) qua hai góc máy | Giải khớp gốc, vẽ riêng, chưa chạy Remotion |
| 05 | [Template dọc](survey/05/spark.mp4) và [nhân vật 10 s](survey/05/actor.mp4) | 12 fps, nhân vật do Codex lập trình |
| 06 | [Phim giấy 12 s](survey/06/film.mp4) có score, lớp cảnh và typography | Template gốc, cài phụ thuộc qua npm, chưa thử live action |
| 07 | [Thư của mẹ 8 s](survey/07/letter.mp4) dùng 01 + GiveMotion + mixer 03 | Danh mục tham khảo, bản thử riêng, nhân vật tĩnh |

## Khoảng cách với V0.1 và thứ tự đề xuất

[Kiểm tra thực tế](survey/gate.json) bằng measure trên JSON ffprobe của từng bản. [post-verify.ts](src/post-verify.ts) loại 5 clip vì audio và 2 clip vì kích thước trước khi xét các điều kiện tiếp theo. Cả 7 đều ngắn hơn 15 s. [source-generator.ts](src/source-generator.ts) hạn chế URL và src. Khả năng của GiveMotion chạy riêng rộng hơn luồng V0.1. Không sửa gate.

1. Ưu tiên clip giải thích và hoạt hình dọc. GPT viết kịch bản và bảng thời gian, chốt mốc thoại trước, dùng 05 hoặc GiveMotion dựng chuyển động, 03 trộn giọng local, BGM và SFX, FFmpeg ghép. Kiểm lại hình theo mốc, giải mã và nghe MP4. Đã đo hai offset thoại trong [03](survey/03/offsets.txt). Chưa có bằng chứng cho giọng Việt, diễn cảm dài, phụ đề từng từ hay khớp môi.
2. Với storytelling và anime, dùng 01 làm nền, 04 cho pose lặp, 06 cho chuyển lớp và nhạc. Cần thử cùng nhân vật qua ba shot, ánh sáng và góc khác nhau trước khi nhận sản xuất phim liên tục. Chưa chứng minh anime toàn chuyển động, camera 3D hay cinematic chân thực.
3. Sau khi chốt mẫu, có thể chia shot cho subagent dùng cùng tài nguyên và timecode, một agent kiểm continuity, âm lượng và đồng bộ. Đo lại trên clip 15–30 s trước khi cân nhắc thay đổi SPEC. Đây là đề xuất, chưa triển khai.

[Bảng SHA-256](survey/manifest.json) cho bằng chứng local. Mỗi JPG lấy sáu thời điểm từ MP4, không thay thế việc xem từng frame. WAV nghe lại là bản mono 16 kHz từ AAC.
