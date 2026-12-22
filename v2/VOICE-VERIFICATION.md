# Kiểm chứng lồng tiếng V0.2.1 · 22/12/2026

Mốc so sánh `3ad8651`. Thử nội bộ trên Windows x64, i7-1165G7, Python 3.11, VieNeu 3.8.7, ONNX CPU, đầu ra 48 kHz. [Cài đặt và sử dụng](VieNeu.md). Bộ nghe cục bộ nằm ở `runs/v2/voice-lab-387/listen.html`. Các tên tệp chứng cứ bên dưới tính từ thư mục này. Gói phim, mẫu giọng, vector, trọng số và nhật ký thử riêng không đi vào Git.

| Hạng mục | Kết luận | Giới hạn |
|---|---|---|
| Ba phản ứng trong lời mới | VERIFIED bằng nghe A/B, ghép hai quãng giọng và thử lặp lại | Sáu mẫu thu sẵn, chưa có phản ứng mới cùng danh tính với người nói. |
| Hai giọng người thật, Anh → Việt | VERIFIED cho enroll, đọc tiếng Việt, đổi lời, phối cùng preset | Đánh giá nghe định tính. Không có thước đo xác nhận danh tính. |
| Người thật nói tiếng Việt → tiếng Việt | NOT_TESTED, thiếu mẫu đáp ứng điều kiện đồng ý | Không dùng giọng có sẵn, giấy phép dữ liệu hay kết quả xuyên ngôn ngữ để lấp khoảng trống. |
| ASR và kiểm biên | VERIFIED cho đối chiếu và gợi ý thu lại | Có bỏ sót và báo nhầm. Mọi câu vẫn phải nghe. |
| Master và bản nghe trong editor | VERIFIED cho gói nội bộ R3 và giải mã cục bộ | Phép thử trình phát không kiểm phần cứng loa, âm lượng hoặc cấu hình cá nhân. |

## Lựa chọn nguồn và công cụ

Giấy phép dưới đây là trường công bố của từng nguồn đã đối chiếu. Điều kiện của một model, dữ liệu huấn luyện, giọng hiến và quyền phân phối một sản phẩm cần xem riêng.

| Nguồn | Giấy phép, phạm vi đã xem | Quyết định |
|---|---|---|
| [VieNeu v3 Turbo b5daee79](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo/blob/b5daee790bf7f94da74232259b4d8388dd2b80a7/README.md), [SDK 3.8.7](https://pypi.org/project/vieneu/3.8.7/) và [3.9.0](https://pypi.org/project/vieneu/3.9.0/), [sea-g2p](https://github.com/pnnbao97/sea-g2p) | Apache-2.0. Kiểm luồng chuẩn hóa, ánh xạ tag và mã SDK. | Giữ [lock TTS](voice-lock.json). Tag đi tới phonemizer không bảo đảm checkpoint diễn đúng. Chưa có đối chứng nghe đủ để đổi SDK hoặc checkpoint. |
| [F5-TTS Vietnamese ViNV-NV](https://huggingface.co/trinhtrantran122/F5-TTS-Vietnamese-100h-ViNV-NV), [ViNV-TTS](https://vlsp.org.vn/vlsp2026/eval/vinvtts) | Model CC BY-NC-SA 4.0. Chỉ khảo sát. | Chưa kiểm chứng CPU ONNX 48 kHz tương đương từ trọng số này. Phạm vi dùng hạn chế hơn. |
| Freesound [cười cao](https://freesound.org/people/OwlStorm/sounds/151223/), [cười trầm](https://freesound.org/people/hsmith1986/sounds/458101/), [thở cao](https://freesound.org/people/monsterthing/sounds/663651/), [thở trầm](https://freesound.org/people/Drkvixn91/sounds/318088/), [hắng cao](https://freesound.org/people/soumen59/sounds/822496/), [hắng trầm](https://freesound.org/people/magicjoshua/sounds/704174/) | CC0-1.0 từng tệp. Tải MP3 HQ, [ghi tác giả, URL, SHA-256 và mốc cắt](vocal-cues/sources.json). | Dùng làm tiếng phản ứng. Không dùng mẫu này để enroll. |
| [Unmute Voice Donation](https://huggingface.co/kyutai/tts-voices/blob/323332d33f997de8394f24a193e1a76df720e01a/README.md#voice-donations), [điều khoản hiến giọng](https://kyutai.org/next/legal/Terms%20of%20Use%20-%20Unmute%20Voice%20Donation%20Project%20v1.pdf) | CC0 riêng thư mục voice-donations. Hai người có lời đồng ý nghe được trong chính đoạn trích. | Dùng hai đoạn tiếng Anh, ghi rõ thoại AI, chỉ kiểm thử nội bộ. Không gán giấy phép này cho toàn repo. |
| [VIVOS](https://huggingface.co/datasets/AILAB-VNUHCM/vivos), [Common Voice](https://commonvoice.mozilla.org/en/terms), [Higgs Multilingual Eval](https://huggingface.co/datasets/bosonai/Higgs-Multilingual-Eval), [Dolly](https://huggingface.co/datasets/dolly-vn/dolly-audio-1000h-vietnamese) | Lần lượt CC BY-NC-SA 4.0, CC0 của bộ phát hành đã xem, CC BY-SA 4.0, nghiên cứu phi thương mại có điều kiện. | Chưa có căn cứ cho phép sao giọng từ người Việt cụ thể trong các mẫu đã xét. Không enroll. |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Viet-ASR](https://huggingface.co/dangvansam/viet-asr/tree/fe418359e096585707032c023cb4c0b0ff67f43e/int8) | Apache-2.0. [Hai wheel 2.0.4](asr-requirements.txt), [bốn tệp](asr-lock.json) có SHA-256. | Chọn cho lượt nhanh, dùng CPU, không nạp lại model theo từng câu. |
| [PhoWhisper-small](https://huggingface.co/vinai/PhoWhisper-small) và [bản ONNX](https://huggingface.co/quinguyen1502/phowhisper-salony-onnx/tree/8cfe14fb3b5b461f9fce0dcd6511d76ddd8ec8a7) | BSD-3-Clause. [Khóa archive và ba tệp giải nén](pho-lock.json). | Chạy tùy chọn trên câu đáng ngờ, cùng runtime, đổi thời gian lấy ít báo nhầm hơn. |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Whisper small q5_1](https://huggingface.co/ggerganov/whisper.cpp), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [CTranslate2](https://github.com/OpenNMT/CTranslate2) | MIT. Đo đường FFmpeg hiện có. Hai gói sau chỉ so phụ thuộc. | Giữ tương thích `.bin`. Lần chạy FFmpeg nạp từng câu trung bình 20,75 giây trên 18 câu. Không suy ra tốc độ cho runner khác. Không cài thêm runtime thứ hai. |
| [Zipformer 30M RNNT](https://huggingface.co/hynt/Zipformer-30M-RNNT-6000h) | CC BY-NC-ND 4.0. Chỉ khảo sát. | Chọn model có phạm vi sử dụng rộng hơn và chạy được với runtime đã thử. |

## Đối chiếu bằng tai

**Biểu cảm.** Nghe 9 WAV ở `ab/`. Cùng lời và Quỳnh Anh, lượt giao trực tiếp cho model cho tiếng “hừ” ngắn ở chỗ cười, gần “hai” ở chỗ thở và “ự ừ” ở chỗ hắng. Lượt ghép nghe được tràng cười, hơi thở ra và tiếng khụ trước câu tiếp theo. Đổi sang Quốc Tuấn, cả ba phản ứng vẫn phân biệt được. Không nghe tiếng tách hay mất vế sau tại mối nối trong các câu này. Khi thử lại với nhiệt độ 0, ASR và căn miệng ở `repeat/`, 6/6 SHA-256 WAV ghép trùng nhau, −20,07 đến −19,99 LUFS, đỉnh lớn nhất −2,25 dBTP. Kết quả lặp trên máy thử không bảo đảm mọi lần sinh đều giống hệt. Hơi vang và màu giọng có thể khác vai.

**Anh → Việt.** Cắt PCM liền từ bản mono 24 kHz, [Hannah](https://huggingface.co/kyutai/tts-voices/blob/323332d33f997de8394f24a193e1a76df720e01a/voice-donations/Hannah.wav) 1,650–8,910 giây và [Jeremy Q](https://huggingface.co/kyutai/tts-voices/blob/323332d33f997de8394f24a193e1a76df720e01a/voice-donations/Jeremy_Q.wav) 0,990–6,725 giây. Kiểm hash gốc và đoạn trích, nghe lời đồng ý, đăng ký bằng `--no-denoise` sau khi kiểm mẫu sạch. Nạp lại hai hồ sơ riêng, tổng hợp mỗi vai hai câu mới, ghép cùng Quốc Tuấn. Xem `cc0/Hannah.json`, `cc0/Jeremy_Q.json`, `cc0/listening.json`, `cc0/mix.wav` (13 giây) và `cc0/vi.srt`.

- Vai A giữ nét sáng và nhịp khá nhanh, ngữ điệu Việt mượt hơn bản nói tiếng Anh. Hỏi về chiếc ô rõ, đoạn sau hơi nhanh.
- Vai B giữ chất trầm ấm qua hai câu, ít hơi hơn gốc. Nghe rõ “sữa” và “Suýt” dù máy chép sai. Dấu và từ đủ hiểu trong các câu kiểm. Không thể đánh giá bảo toàn dấu hoặc giọng vùng miền so với người gốc chỉ nói tiếng Anh.

**Việt → Việt.** Sàng lọc ngôn ngữ 228 bản hiến bằng nhận dạng cục bộ trên cả bản và nửa sau, không có ứng viên được nhận ra là tiếng Việt (`donors-lang.json`). Đây là sàng lọc tự động. Hủy tư cách bằng chứng của hai thử nghiệm dựng lại mẫu preset ban đầu sau khi đối chiếu [phản hồi của tác giả](https://github.com/pnnbao97/VieNeu-TTS/issues/222#issuecomment-7330580774). Hồ sơ đó đã bị vô hiệu hóa. `RETRACTED-R2.json` đánh dấu phạm vi thu hồi. Chỉ dùng R3 để nghiệm thu. Thiếu xác nhận của người nói thì giữ NOT_TESTED cho phép thử này.

## ASR và giới hạn bắt lỗi

Đối chiếu các WAV theo hash trên máy local. Trình thử `recheck.py` tắt kết nối socket Python và bật `HF_HUB_OFFLINE=1`. Không đưa lời mong đợi vào bộ giải mã. Trên kho tuyển giọng cũ, đo biên trước đệm, chép lời sau hậu kỳ ở nhóm chính. Tập mở rộng kiểm WAV lưu trữ tại chỗ. Phân nhóm trước theo ghi nhận nghe đã có, giữ riêng các câu cố ý đổi nội dung. Trang nghe có đủ 183 mẫu được chấm từ hai đợt, không tính 403 câu không có nhãn. Không dùng kết quả để ước lượng cho toàn bộ người nói.

| Tập đối chiếu | Nhanh | Kiểm chéo | Cách đọc |
|---|---:|---:|---|
| Hụt đầu đã đánh dấu | 12/12 | 12/12 | Đề nghị đúng |
| Hụt đầu giữ riêng | 8/8 | 8/8 | Đề nghị đúng |
| Đạt trong mot-cham-mua | 1/6 | 0/6 | Báo nhầm |
| Đạt giữ riêng | 1/12 | 0/12 | Báo nhầm |
| Cố ý thiếu đầu, thiếu giữa, lặp, thay ý | 4/4 | 4/4 | Đề nghị đúng. Câu nguyên bản 0/1 báo nhầm. |
| Mở rộng, hụt đầu nhẹ | 11/16 | 11/16 | 68,75% phát hiện. Còn 5 bị bỏ sót. |
| Mở rộng, điểm nghe 3 | 25/119 | 2/119 | 21,01% và 1,68% báo nhầm theo nhãn cũ |
| Mở rộng, năm lỗi khác | 0/5 | 0/5 | Có cờ 5/5, không đề nghị thu lại |

Mẫu số là số câu. Tử số là số **gợi ý thu lại sau khi kết hợp kiểm biên**, không phải số câu ASR tự nhận đúng. Trên 20 lỗi đầu, đối chiếu chữ đầu chỉ gắn cờ 9/20, mọi khác biệt ASR 15/20, kiểm biên riêng bắt 20/20. Trên 18 câu đạt, 11 có khác lời máy chép nhưng chỉ 2 bị gợi ý ở lượt nhanh và 0 sau kiểm chéo. Ở tập mở rộng, 15/16 câu hụt đầu và 68/119 câu đạt có ít nhất một cờ. Giữ bước nghe và phiếu gắn hash ngay cả khi danh sách gợi ý rỗng.

- Nghe lại `news-t05` của Thái Sơn thấy thiếu phụ âm trong “Từ sáu giờ”, máy tự điền trọn từ. Trong năm ca bỏ sót, “chuyến” và “bóng” có âm mở rất ngắn dù trước đó có khoảng đệm. Hai báo nhầm theo phiếu cũ là `dialog-t25` và `sell-t07`. Câu bán hàng vẫn nghe “rối” dù máy bỏ chữ đó. Một số nhận xét lệ thuộc tai nghe, đặc biệt âm nhẹ, nhanh và giọng địa phương.
- Lượt thu mới ở `retake/` có “Gấp đôi” nghe gần “Tập đôi”. Gợi ý `news learn` rồi thu lại đúng hai ID bằng giọng khác. Câu đối chứng và timing Rhubarb giữ nguyên hash. Lượt sau không còn gợi ý, vẫn còn bất đồng về “à”. `evidence.json` có hash và danh sách từng lượt.
- 43 câu chính dài 176,07 giây. Tổng thời gian gọi kiểm nhanh 11,60 giây, trung bình 270 ms, trung vị 271 ms, p95 436 ms. Khi kiểm chéo 15 câu, tổng 61,08 giây, trung bình 1.421 ms, trung vị 346 ms, p95 4.713 ms. Cộng riêng 2,15 và 2,11 giây nạp ban đầu. Lượt hai nạp khi cần. Xem `report-viet-asr.json`, `report-viet-asr+pho.json`, `whisper-probe.json`, `soak-summary.json` và `recheck-summary.json`.

## Phim nội bộ và hồi quy

**Quên gì nữa?** R3 tại `release/jobs/quen-chiec-o-387/revisions/r3/variants/main/`. Sáu câu, ba vai, SRT sạch, ba phản ứng, hình minh họa và chữ gắn hình. Đã nghe từng câu, mix, master lẫn bản nghe. Xem 24 frame được QA chọn và kiểm hình trong cảnh. Hắng giọng trầm hơn giọng nữ, tiếng cười và hơi thở có thêm độ vang. Câu mở đầu nghe “tạnh” dù Viet-ASR ghi “tạm”. Không kiểm lip-sync của khuôn mặt. Nhật ký `review3/history.jsonl` ghi đủ score, preview, approve, render, qa, review, gate, deliver, verify và gate trên bản đóng gói.

- Master H.264, AAC mono 48 kHz, 17 giây, 1280 × 720, 24 fps, −20,52 LUFS, −2,17 dBTP, lệch mix và lời 0 mẫu, không chồng thoại. SHA-256 `631671964c3d3e3a5c69b8a1e769ec85ee704cd9b65a7114ee57de8ed0196f31`.
- `preview-vscode-r3.mp4` sao nguyên luồng hình, MP3 stereo 48 kHz, lệch 0 mẫu, tương quan 0,999985 mỗi kênh. DLL của VS Code giải mã 710/710 gói MP3, thiếu decoder AAC. Mở được video qua trình xem tích hợp. Trong webview kiểm thử tách biệt của VS Code 1.151.1, Electron 43.8.13 giải mã 0 byte tiếng AAC và 408.960 byte MP3 khi phát đủ 17 giây ở 1×, lần lượt rớt 5 và 3 frame. Cả hai lượt tự động đều tắt tiếng đầu ra. Kết quả này kiểm đường giải mã. Chrome chạy trang nghe offline, phát đủ 408 frame và kiểm 183 SHA-256. Xem `preview-r3.json`, `codec-r3.json`, `vscode-webview.json`, `player-test.json`.
- Bộ lệnh [hồi quy](VieNeu.md) có 74 test gốc và 24 test mới trong [test_voice_tools.py](test_voice_tools.py). Tất cả đạt. Chạy thêm contracts, media sources, negative, acceptance. Kiểm lại 12 manifest và so kết quả chạy 7 score trên bản sao tạm với mốc cũ, 35 đầu ra trùng hash. Đối chiếu danh sách và SHA-256 của đủ 479 tệp trong `v2/jobs/`, gồm cả job ngoài Git. Xem `before-tests.log`, `after-tests.log`, `after/tests.json`, `replay-after.json`, `rescore-after.json`, `before-jobs.json` và `after-jobs.json`.
