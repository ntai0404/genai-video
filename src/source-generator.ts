import { parse, type DefaultTreeAdapterMap } from "parse5";
import { ensure, type Draft } from "./script-generator.js";
import type { Board } from "./storyboard-builder.js";

const escapeText = (s: string) =>
  s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
export function generateSource(b: Board, d: Draft) {
  const js: string[] = [];
  ensure(!/<\/style|@import|url\s*\(/i.test(d.css), "Inline local CSS only");
  const sections = b.entries.map((e, i) => {
    const { art, motion } = d.scenes[i];
    ensure(
      !/<\/?(?:script|style|section|link|iframe|object|embed|html|body|head|base|meta)\b/i.test(
        art,
      ),
      "Invalid scene markup",
    );
    ensure(motion.length, "Missing motion");
    const chain = motion
      .map(([selector, props, t, method = "to"]) => {
        ensure(
          ["to", "from"].includes(method) &&
            Number.isFinite(t) &&
            t >= 0 &&
            t < e.duration,
          "Invalid tween",
        );
        return (
          "." +
          method +
          "(" +
          [selector, props, t].map((x) => JSON.stringify(x)).join(",") +
          ")"
        );
      })
      .join("");
    js.push("gm.timeline('#s" + e.index + "')" + chain + ";");
    return (
      '<section class="scene" id="s' +
      e.index +
      '" data-start="' +
      e.startTime +
      '" data-duration="' +
      e.duration +
      '">' +
      art +
      "<h1>" +
      escapeText(e.textOverlay) +
      "</h1></section>"
    );
  });
  const page =
    '<!doctype html><html data-width="1920" data-height="1080" data-fps="30" data-duration="' +
    b.totalDuration +
    '"><head><meta charset="utf-8"><style>' +
    d.css +
    "</style></head><body>\n" +
    sections.join("\n") +
    "\n<script>" +
    js.join("\n").replaceAll("<", "\\u003c") +
    "</script></body></html>";
  inspect(page, b);
  return page;
}
export function inspect(page: string, b: Board) {
  const elements: DefaultTreeAdapterMap["element"][] = [];
  function walk(n: DefaultTreeAdapterMap["node"]) {
    if ("tagName" in n) {
      ensure(
        !["link", "iframe", "object", "embed", "base"].includes(n.tagName),
        "External content",
      );
      for (const a of n.attrs)
        ensure(
          !/^(src|href|on.*|srcdoc|data|action)$/i.test(a.name) &&
            !/url\s*\(/i.test(a.value),
          "External resource or event handler",
        );
      elements.push(n);
    }
    if ("childNodes" in n) n.childNodes.forEach(walk);
  }
  walk(parse(page));
  const tags = (name: string) => elements.filter((e) => e.tagName === name);
  const attr = (e: (typeof elements)[number], k: string) =>
    e.attrs.find((a) => a.name === k)?.value;
  const root = tags("html")[0],
    sections = tags("section");
  ensure(
    tags("script").length === 1 &&
      tags("style").length === 1 &&
      !/@import|url\s*\(/i.test(page),
    "External or extra stylesheet/script",
  );
  ensure(
    ["width", "height", "fps"].every(
      (k, i) => attr(root, "data-" + k) === ["1920", "1080", "30"][i],
    ),
    "Canvas mismatch",
  );
  ensure(sections.length === b.entries.length, "Scene count mismatch");
  const total = Number(attr(root, "data-duration"));
  const sum = sections.reduce((s, node, i) => {
    const e = b.entries[i];
    ensure(
      attr(node, "class") === "scene" &&
        attr(node, "id") === "s" + e.index &&
        attr(node, "data-start") === String(e.startTime) &&
        attr(node, "data-duration") === String(e.duration),
      "Scene timing mismatch",
    );
    return s + Number(attr(node, "data-duration"));
  }, 0);
  ensure(
    total === b.totalDuration && Math.abs(sum - total) < 1e-9,
    "Duration mismatch",
  );
  return { sum, total };
}
