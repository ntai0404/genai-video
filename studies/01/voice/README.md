# Thử giọng Việt offline · 17/12/2026

**VERIFIED.** Chín WAV mono PCM16 48 kHz, [lời gốc, độ dài, số sample và SHA-256](voice.json). Dùng a1–3 cho phim anime, b1–3 cho phim cảng cá và c1–3 cho clip cà phê. Đây là đầu vào âm thanh tách riêng. Các bản dựng sau có thể kéo giãn hoặc phối lại. Không cần model để phát các WAV đã lưu.

## Đối chứng nghe

**VERIFIED.** Tổng hợp local bằng hai bộ trọng số Piper, cùng chín câu. Đã nghe hai lượt A/B nối theo thứ tự a1 đến c3, mỗi lượt lấy từ PCM, hạ xuống 16 kHz và thêm 1/3 s giữa các câu để nghe. Không có âm nền trong phép so sánh này.

| Bản | Dấu vết | Nhận xét khi nghe |
|---|---|---|
| A · vais1000-medium | 22.050 Hz gốc, một giọng, noise_scale 0,5 và noise_w 0,333. 0,708–1,939 s sau trim | Đọc rõ “Bố ơi” và “cảng cá”, giọng nữ miền Bắc. Hơi nhanh và đều, nhất là b2, c2. Âm “thử” hơi cụt. Chọn A cho cả ba thử nghiệm. |
| B · 25hours_single-low | 16.000 Hz gốc, 0,752–2,032 s sau trim. Piper báo Missing phoneme from id map ở các ký hiệu 2, 4, 5, 6 và U+032A. [Số đo](alternate.json) | Nghe sai “Bố” thành âm gần “bụ”, “cảng cá” gần “càng cá”, nhầm nhiều từ ở c3. Loại bản này, giữ WAV thử trong runs/vo/ab trên máy, không phân phối. |

**NOT_TESTED.** Không có bản thu người thật đã được phép cho chín câu mới. Không coi A/B hai model là A/B với diễn viên. Chưa đo độ chính xác âm vị, khả năng đọc văn bản dài, đánh giá mù của người bản ngữ, độ phù hợp khẩu hình hay độ rõ dưới nhạc phim ở bước này. **INFERRED.** Dùng thêm khoảng nghỉ khi cần diễn xuất, rà lại phụ đề và độ dài khi đổi câu.

## So người thật với Piper trên cùng ba âm tiết

**VERIFIED · 17/12/2026.** [Mẫu người thật](test/human.wav) do Jessica Nguyen đọc, Pamputt thu cho Lingua Libre, [trang nguồn Wikimedia](https://commons.wikimedia.org/wiki/File:LL-Q9199_%28vie%29-Jessica_Nguyen_%28Pamputt%29-anh_h%C3%B9ng_ca.wav), [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Đã kiểm tra trường Artist, LicenseShortName và LicenseUrl trong imageinfo, tải WAV gốc. [Mẫu Piper A](test/piper.wav) chỉ nhập văn bản “anh hùng ca”, không dùng mẫu người thật để tổng hợp hay sao giọng. [Timing và hash bản tổng hợp](test/voice.json).

| Nguồn | Tần số | Độ dài file | Khoảng vượt 3% peak từ đầu đến cuối |
|---|---:|---:|---:|
| Người thật | 44.100 Hz | 1,779 s | 0,302–1,753 s |
| Piper | 48.000 Hz | 0,685 s | 0,009–0,677 s |

**VERIFIED.** Nghe nối tiếp sau khi hạ về mono 16 kHz, cân đỉnh và thêm khoảng nghỉ 0,5 s. Cả hai nghe ra “anh hùng ca”. Mẫu thật tách âm tiết rõ hơn, có nền nhiễu nhẹ. Piper đọc nhanh và nối âm, giọng sạch hơn. Ngưỡng peak bao gồm nhiễu, không phải căn chỉnh âm vị. **NOT_TESTED.** Không thể kết luận về diễn xuất, khẩu hình hay giọng vùng miền từ ba âm tiết. Chưa có bản người thật cho chín câu phim.

Để lặp phần tổng hợp trong thư mục voice, chạy `python -B -c "import read; read.texts={'piper':'anh hùng ca'}; read.generate('vais1000-medium',read.cache/'ab-human')"`.

## Nguồn và giới hạn

- **VERIFIED.** Runtime [Piper 1.9.2](https://pypi.org/project/piper-tts/1.9.2/) ghi GPL-3.0-or-later trong METADATA. [Model card A](https://huggingface.co/rhasspy/piper-voices/blob/main/vi/vi_VN/vais1000/medium/MODEL_CARD) ghi [VAIS 1000 Vietnamese Speech Synthesis Corpus](https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) cho dữ liệu, fine-tune từ hifi_tts_92. Đã dùng nội dung tiếng Việt mới, trim biên dưới 0,4% đỉnh có chừa đệm, resample và chuẩn hóa peak. [Model card B](https://huggingface.co/rhasspy/piper-voices/blob/main/vi/vi_VN/25hours_single/low/MODEL_CARD) ghi giấy phép dataset Unknown. [Danh mục](https://huggingface.co/rhasspy/piper-voices/blob/main/voices.json) khớp MD5 cả hai cặp ONNX/config khi tải. Không đưa wheel hoặc trọng số vào Git.
- **NOT_TESTED.** Không suy từ license dataset ra quyền thương mại toàn bộ voice, model hoặc phim. Cần rà quyền riêng nếu phát hành sản phẩm thương mại.

## Tái tạo từ gốc project

**VERIFIED.** Windows Python 3.11.9, NumPy 1.26.4, SciPy 1.15.3, onnxruntime 1.23.2 có sẵn. Cài wheel Piper vào thư mục riêng. Chỉ tải tệp công khai, không gửi văn bản đi suy luận. Lần đầu dùng import piper là bí danh của piper_tts. Script lưu lại dùng tên mới và ghi kết quả riêng để không ghi đè WAV đang dùng.

```powershell
New-Item -ItemType Directory -Force runs/vo | Out-Null
python -m pip install --no-cache-dir --only-binary=:all: --no-deps --target runs/vo/libs piper-tts==1.9.2
$src = "https://huggingface.co/rhasspy/piper-voices/resolve/main/vi/vi_VN/vais1000/medium"
foreach ($f in "vi_VN-vais1000-medium.onnx","vi_VN-vais1000-medium.onnx.json") {
    curl.exe -fLsS "$src/$f" -o "runs/vo/$f"
}
python -B studies/01/voice/read.py
```

[read.py](read.py) kiểm SHA-256 của model A và config trước khi chạy. Ghi vào runs/vo/regenerated. Suy luận có nhiễu ngẫu nhiên, không yêu cầu cùng byte. Khi đổi take cần đo lại cue. Để so B trong môi trường thử, dùng cùng cách tải với đoạn đường dẫn 25hours_single/low và tên vi_VN-25hours_single-low, sau đó gọi generate("25hours_single-low", cache / "ab") từ module read.py.
