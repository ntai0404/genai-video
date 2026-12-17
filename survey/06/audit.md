# 06 · code-films

**PASS renderer · PARTIAL quy trình** · [tschwarz-bp/code-films @ 393362d1a](https://github.com/tschwarz-bp/code-films/tree/393362d1a426744a35fe10bd1bb66070cd5fb39e)

MIT. AGENTS.md:11 chỉ định Opus, loại chỉ dẫn này khỏi thử nghiệm.

Trong runs/upstream/06, Bun 1.3.14 báo UnknownLockfileVersion (v2) khi cài frozen. Dùng npm cài phụ thuộc riêng trong clone, giữ nguyên renderer.

```powershell
npm.cmd install --no-save --no-package-lock --ignore-scripts --no-audit --no-fund puppeteer-core@24.43.1
$env:CHROME_PATH="$env:LOCALAPPDATA\ms-playwright\chromium-1208\chrome-win64\chrome.exe"; bun tools/render.ts video template; if(!$LASTEXITCODE){Copy-Item template/out/film.mp4 ../../../survey/06/film.mp4}
```

template/film.html:31,347–387 dựng nền giấy, đồi, mặt trời và tiêu đề theo thời gian, 526–545 tổng hợp nhạc. tools/render.ts:26–33,93–115 gọi Chromium, lấy 144 mẫu chuyển động, FFmpeg xuất 288 frame 24 fps và trộn AAC. Có thể giao từng HTML độc lập cho agent rồi ghép cùng fps, chưa thử phân việc hay thu mic qua booth.

[Phim mẫu gốc](film.mp4) · [6 khung](film.jpg) · [probe](film.json). Decode 0, 12 s 1080p, mặt trời mọc sau đồi, chữ hiện từng phần. Nghe nhạc nền, tiếng gõ, chim và chuông kết. Chưa kiểm tra thoại.
