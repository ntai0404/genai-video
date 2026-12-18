# Hồi âm · kế hoạch đối chiếu trước sản xuất

18/12/2026, từ 746e1e5. Thử nghiệm nội bộ về chất lượng phim. Frontier kiểm được những thao tác như đổi tư thế, theo đường chuyển động hoặc đồng bộ tiếng. Chưa có căn cứ dùng kết quả đó để khẳng định diễn xuất đạt chất lượng sản xuất. Không sửa studio hoặc SPEC. Không dùng lại nhân vật frontier.

## Tham chiếu cố định

[京都アニメーション CM「想像編」](https://www.kyotoanimation.co.jp/company/cm/imagination/) · [bản phát từ trang của hãng](https://www.youtube.com/watch?v=Mp3vtjlz07Q&t=20s). Đoạn 20,500 đến trước 26,500 giây, đúng 6 giây, mốc dưới tính từ đầu đoạn. Nguồn nội bộ ref.mp4 SHA-256 11d8825b053a283e80048edf9f2465d5f9765d1f7bbd50c009a892fc11ed7937. Chỉ quan sát phân tích, không nạp hình vào bộ sinh, không lấy tiếng đưa vào phim và không phát hành bản cắt. Quyền phân phối lại chưa xác minh.

| Mốc xấp xỉ | Điều thấy và nghe được | Đòi hỏi với bài thử |
|---|---|---|
| 0–0,5 | Hai cổ tay có lớp áo, ngón tay ép vật. Viền màu mảnh, nếp gấp tiết chế. Xanh lá nhòe dưới nền ấm. | Một vật nhỏ phải đọc ra được cả hành động lẫn chất liệu. |
| 0,5–2,1 | Toàn cảnh đứng trước trường. Dáng hai người rõ, dòng người đi phía sau và một vai áo che ống kính ở tiền cảnh. Tán lá có nhiều lớp sáng, màu áo tách khỏi cây. | Tạo chiều sâu, kiểm soát điểm nhìn và ánh sáng trong cùng không gian. |
| 2,1–3,0 | Cận qua vai, mắt chuyển từ nhìn trực diện sang khép khi cười. Khăn sọc và tóc nhận diện được ở góc đảo. Thoại có khoảng chờ trên nền đàn. | Cảm xúc phải đổi qua mắt, má và miệng. Cắt theo tác nhân, giữ trục nhìn. |
| 3,0–4,7 | Đảo góc. Cô gái lấy hơi, đổi khẩu hình, khép mắt rồi quay. Cằm dẫn, vai theo, đuôi tóc văng, đổi cung rồi hạ. Nét mặt giữ đúng tỉ lệ qua góc nghiêng. | Có chuẩn bị, gia tốc, quán tính và điểm dừng. Không chấp nhận trượt nét hay chỉ đổi ảnh. |
| 4,7–6,0 | Vai áo qua sát ống kính đổi độ nét. Ánh hồng, hạt sáng và nhiều vật thể đi qua các lớp khi mở ra không gian tưởng tượng. Tiếng và nhạc cùng nâng điểm rơi. | Cú mở cảnh cần liên kết bằng hướng, màu, âm và chuyển động có chủ ý. |

Đây là phân tích đầu ra, không suy đoán phần mềm hoặc cách họ làm. Thử độ thuyết phục của một nhịp diễn và chuyển cảnh. Không thử tái tạo tác phẩm, diễn xuất đôi hay chất lượng lồng tiếng của hãng.

## Rà lại nguồn trong runs/upstream

| Bản checkout | Tệp đọc lại | Quyết định |
|---|---|---|
| [gpt-image-skill](https://github.com/GENEXIS-AI/gpt-image-skill) 3be04a6 | gpt-image/SKILL.md | Sinh và sửa từ mẫu nhân vật gốc bằng công cụ native. Không cài skill hay gọi API. |
| [huashu-art-motion](https://github.com/alchaincyf/huashu-art-motion) ca7faa6 | scripts/storyboard_lint.py | Giữ logic mỗi cảnh có chủ thể và động từ cụ thể. Bỏ các quy ước màu và độ dài phục vụ format khác. |
| [explainer-video](https://github.com/doorlessai/explainer-video) 87e202f | core/audio/mix_master.py | Dùng chung bản mix theo cue. Chọn chất âm theo cảnh. |
| [cartoon-shorts-kit](https://github.com/WinkLore/cartoon-shorts-kit) 168c535 | kit/character/motion.ts | Điều khiển nhịp nhanh chậm bằng thời gian giữ hình, không dùng nhân vật có sẵn. |
| [code-cartoon](https://github.com/famfamfam/code-cartoon) 76ab9f7 | skills/code-cartoon/references/storyboard.md | Một biến chuyển kể được bằng một câu. |
| [code-films](https://github.com/tschwarz-bp/code-films) 393362d | tools/render.ts | Xem bản dựng ở các điểm nghi ngờ và kiểm cả MP4. Không cần vẽ lại bằng Canvas. |
| [awesome-fable-5-2-videos](https://github.com/mofa-si/awesome-fable-5-2-videos) dc4d606 | prompts/cryptoninjanime-296118.md | Tách ý đồ dựng theo nhạc khỏi dịch vụ ngoài. Kho prompt không chứng minh có công cụ sinh chuyển động ở đây. |

## Cùng đề bài và thước đo

**Hồi âm**. Trực đêm trong hải đăng, một nữ điện báo viên trưởng thành chờ tín hiệu. Máy bất ngờ sáng, cô nhận ra lời đáp, mỉm cười rồi ngoảnh ra biển. Một con cá đuối khổng lồ bằng ánh sáng lướt lên khỏi sóng. Tóc bob màu đồng, kẹp trăng khuyết vàng, áo khoác xanh đậm cổ cao, mắt xanh biển. Nguồn vàng trong phòng đối lập ánh ngọc lam từ biển. Toàn bộ hình và âm được phép sáng tạo. Phim không lời để thử khả năng kể bằng diễn xuất. 

| Giây | Bố cục, động tác và âm |
|---|---|
| 0–1 | Đặc tả điện báo bằng đồng. Ngón tay chờ, tín hiệu bật xanh ngọc tại 0,50. Mưa và tiếng máy nhận. |
| 1–3 | Cận nữ trực máy cúi mệt, mắt bắt sáng rồi nhấc lên, từ ngỡ ngàng đến nụ cười nhẹ nhõm. Âm trả lời, nhạc hé mở. |
| 3–4,25 | Ngoảnh nhanh về phía cửa sổ bên phải màn hình. Mắt và đầu dẫn vai, tóc văng trễ, tiếng vải và gió. |
| 4,25–6 | Mở rộng theo hướng mắt. Cá đuối sáng nâng cánh trên biển đêm, bụi nước sáng, âm trầm mở không gian rồi ngân. |

A thử diễn bằng từng hình vẽ có chỉ đạo và chọn thời gian phơi hình. B thử giao các pha trung gian cho [RIFE chạy local](https://github.com/nihui/rife-ncnn-vulkan/releases/tag/20221029) từ các tư thế chọn lọc trên cùng thiết kế. Nếu không chạy được thì thử bù chuyển động bằng minterpolate của FFmpeg và ghi rõ. Loại hoạt họa bằng rig tự viết, kéo giãn một tranh tĩnh và dịch vụ AI ngoài. Không có đầu gọi video native trong danh mục công cụ phiên này. Không suy ra giới hạn các môi trường khác.

Cùng bốn cảnh, thời lượng, mốc âm và tình tiết. Khóa yêu cầu trước lần sinh đầu. Cả hai phải đạt đồng thời các điểm sau khi xem ở tốc độ 1× so với đoạn chuẩn.

1. Nét và hình khối có chủ ý, không sôi nền, biến dạng mặt, đổi tuổi, sai tay hay trôi điểm nhận diện.
2. Không cần đọc đề vẫn hiểu tín hiệu dẫn đến thay đổi tâm trạng và hành động. Ánh mắt, nhịp thở và nụ cười có trọng lượng.
3. Cú xoay có cung, chuyển trọng tâm, tóc trễ và hạ đúng lúc. Không cắt giật giữa tư thế, nhòe kép hoặc tan chảy.
4. Góc máy và phối cảnh dẫn mắt xuyên các cú cắt. Ánh sáng tác động lên vật, các lớp có khoảng cách, cú mở cuối đủ lực.
5. Nhịp phim và âm tạo một sự kiện trọn vẹn. Không có đoạn chờ vì thiếu hình hay tiếng gây phân tán.

Một lỗi phá cảm giác xem là FAIL. Thiếu phép quan sát bắt buộc là BLOCKED cho phép đó. Không bù điểm giữa các mục. PASS cần xem đủ ở 1×, có đánh giá độc lập và đạt tất cả. Đo kỹ thuật chỉ giúp xác định bản thử và lỗi phát. Dừng sau hai cách, phân biệt kết luận cho bản dựng với giới hạn chung của công nghệ. Không có đầu ra nào mặc nhiên được bàn giao sản xuất.
