# Hồi âm · Âm thanh dùng chung cho A và B

Dùng [mix.wav](../../../runs/anime-study/score/mix.wav) ở 0,000 giây, giữ nguyên hai kênh và mức âm. Cùng thư mục có `music.wav` và `effects.wav` để nghe riêng. Cả ba đều là PCM 24 bit, 48 kHz stereo, 288.000 mẫu mỗi kênh. [hoi_am.py](hoi_am.py) tổng hợp toàn bộ nhạc và hiệu ứng từ dao động, nhiễu và các đáp ứng phòng tự tạo. Không có thoại, mẫu âm bên ngoài hay tiếng phim tham chiếu.

| Giây | Mẫu bắt đầu | Dấu âm |
|---|---:|---|
| 0,000 | 0 | Mưa trên mái và giọt nước sát kính. |
| 0,500 | 24.000 | Rơ-le gõ hai nhịp ngắn, một nhịp dài. Tín hiệu ở 880 Hz. |
| 1,125 | 54.000 | Piano đáp từ nốt La thấp hơn một quãng tám. Dây nâng giai điệu ở nụ cười. |
| 3,050 | 146.400 | Cổ áo chuyển trước, tóc lướt trễ. Gió sang phải rồi lắng ở 4,12 giây. |
| 4,250 | 204.000 | Trầm xuống nốt Rê, sóng mở rộng và những âm cao ngân theo cánh. |

## Kiểm nghe ngày 18/12/2026

Đã nghe trọn WAV ở 1×, kiểm thêm mono và AAC 192 kb/s. Mốc máy rõ trên mưa, tiếng vải nhẹ hơn bản nháp 3 khoảng 4,6 dB ở 3,2–3,9 giây. Khoảng lắng ngắn giữ lực cho đoạn biển. Nhạc cụ và mưa là âm tổng hợp. Chưa đánh giá đồng bộ với hai bản hình tại bước này.

- WAV có mức −16,97 LUFS, đỉnh thực −2,06 dBTP. SHA-256 `c06bc90850ca8c543ad37baa79cc5913ebb7369232570ea7cf617100b88cffa8`.
- AAC thử riêng có mức −17,05 LUFS, đỉnh thực −2,11 dBTP. Độ lệch 0 mẫu ở bảy cửa sổ 200 ms từ 0,5 / 1,125 / 2,38 / 3,3 / 3,65 / 4,25 / 5,18 giây. Container dài 6 giây. FFmpeg giải mã thô thêm 768 mẫu đệm cuối.
- Từ gốc project, chạy `python -B v2/anime-study/score/hoi_am.py check01` với tên lượt mới. Kết quả ở `runs/anime-study/score/check01/`. Seed 12182026, Python 3.11.9, NumPy 1.26.4, SciPy 1.15.3. Bản chính khớp từng byte với lần thử 5. Mất 10,39 giây gồm nạp thư viện, 9 giây CPU, đỉnh 155,66 MiB RAM. Kiểm âm với FFmpeg 8.0.1. Không gọi dịch vụ ngoài.
