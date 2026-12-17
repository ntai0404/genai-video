import { writeFileSync } from "node:fs";
function author() {
  let angles = Array.from({ length: 180 }, (_, i) => i);
  let rays = angles
    .map(
      (i) =>
        '<path transform="rotate(' +
        i * 2 +
        ')" d="M0 -248 L0 -' +
        (278 +
          Math.round(
            (Math.cos(i * 0.105) ** 4 * 0.55 + 0.45) * ((i * 73) % 141),
          )) +
        '" stroke="#ffd893" stroke-width="' +
        (1 + (i % 4)) +
        '" opacity=".' +
        (10 + (i % 12)) +
        '"/>',
    )
    .join("");
  let sky = angles
    .map(
      (i) =>
        '<circle cx="' +
        ((i * 819) % 1920) +
        '" cy="' +
        ((i * i * 137 + i * 23) % 1080) +
        '" r="' +
        ((i % 4) * 0.4 + 0.5) +
        '" opacity=".' +
        (2 + (i % 6)) +
        '"/>',
    )
    .join("");
  let css = `body{margin:0;background:#070b16;color:#fff8e6;font-family:"Segoe UI",sans-serif}
.scene{background:radial-gradient(ellipse at 71% 48%,#182237,#070b16 59%);overflow:hidden}
.sky,.corona,.sun,.moon,.halo,.arc,.pointer,header,footer,h1,p,.idx,.badge{position:absolute}
.sky{inset:0;opacity:.63}
header,footer{left:110px;right:110px;display:flex;align-items:center;justify-content:space-between;font-size:23px;letter-spacing:5px;text-transform:uppercase;font-weight:600}
header{top:65px}footer{bottom:65px}
header b{color:#ffca82}header span{font-size:26px}
h1{left:110px;top:392px;font:600 102px/1.18 "Segoe UI",sans-serif;margin:0;letter-spacing:-3px}
p{top:555px;left:114px;width:620px;font-size:38px;line-height:1.4;color:#d4dfef;margin:0}
.idx{top:308px;left:115px;letter-spacing:6px;font-size:26px;color:#ffc47c;font-weight:600}
.corona,.arc{left:850px;top:40px;width:1000px;height:1000px}
.sun,.moon,.halo{width:500px;height:500px;top:290px;left:1100px;border-radius:50%}
.halo{background:radial-gradient(closest-side,#fffceb 48%,#ffdf95 50%,#ff8d3760 56%,#ff7b2118 77%,transparent 99%);transform:scale(2)}
.sun{background:radial-gradient(circle at 40% 40%,#fffad5,#ffe599 63%,#ffb252 90%);box-shadow:0 0 32px #fff6b5}
.moon{background:radial-gradient(circle at 22% 20%,#111a2a,#050812 63%);box-shadow:inset 0 1px 2px #fff4}
.badge{right:110px;top:50px}
footer span{color:#a6b7d5}
footer i{display:inline-block;width:168px;height:3px;background:#384155;margin-left:8px}
footer i.on{background:#ffcb82}
#s2 .sun{background:#fff;box-shadow:0 0 50px #ffdd9f}
#s2 .halo{opacity:.67}`;
  let scenes = [
    ["Một phần", "Mặt Trăng bắt đầu che khuất đĩa Mặt Trời.", -430, 0],
    [
      "Toàn phần",
      "Đĩa sáng bị che kín. Vành nhật hoa hiện ra quanh Mặt Trăng.",
      0,
      0,
    ],
    ["Tái xuất", "Mặt Trăng đi tiếp. Ánh sáng Mặt Trời dần trở lại.", 0, 510],
  ].map(([textOverlay, visual, x, y], i) => ({
    duration: 6,
    visual,
    textOverlay,
    art:
      '<svg class="sky" viewBox="0 0 1920 1080" fill="#fff">' +
      sky +
      '</svg><div class="halo"></div><svg class="corona" viewBox="-500 -500 1000 1000">' +
      rays +
      '</svg><div class="sun"></div><div class="moon" style="left:' +
      (1100 + x) +
      "px;transform:scale(" +
      1.012 +
      ')"></div><svg class="arc" viewBox="-500 -500 1000 1000" fill="none" stroke="#ffd89a"><circle r="407" stroke-opacity=".28"/><circle r="422" stroke-dasharray="1 21" stroke-width="6" opacity=".45"/><circle cx="407" r="7" fill="#ffce84"/></svg><header><b>◐　Thiên văn học</b><span>Nhật thực toàn phần</span></header><div class="idx">GIAI ĐOẠN　0' +
      (i + 1) +
      "</div><p>" +
      visual +
      "</p><footer><span>Mô phỏng · Không theo tỉ lệ</span><div>" +
      [0, 1, 2]
        .map((j) => '<i class="' + (j <= i ? "on" : "") + '"></i>')
        .join("") +
      "</div></footer>",
    motion: [
      [".moon", { x: y - x, duration: 6, ease: "none" }, 0],
      [".arc", { rotation: 18, duration: 6, ease: "none" }, 0],
      [
        ".corona",
        {
          rotation: 29,
          scale: i === 1 ? 1.2 : 1.02,
          duration: 6,
          ease: "sine.inOut",
        },
        0,
      ],
      [".idx", { opacity: 0, x: -24, duration: 0.55 }, 0, "from"],
      ["h1", { opacity: 0, y: 28, duration: 0.65 }, 0.13, "from"],
      ["p", { opacity: 0, y: 22, duration: 0.7 }, 0.48, "from"],
    ],
  }));
  return {
    css,
    scenes,
    narrative:
      "Ba giai đoạn nhật thực toàn phần: che một phần, che kín đĩa sáng để lộ vành nhật hoa, rồi ánh sáng tái xuất khi Mặt Trăng đi tiếp.",
    concepts: [
      "nhật thực toàn phần",
      "ba giai đoạn",
      "giải thích bằng tiếng Việt",
    ],
  };
}
writeFileSync(process.argv[2], JSON.stringify(author(), null, 2), {
  flag: "wx",
});
